#!/bin/bash
# Task 0876a: the rented machine from Amazon's CloudShell (a black window inside the browser). The owner pastes these lines.
#   bash rent.sh limit            asks Amazon to allow a machine this big (days before; costs nothing)
#   bash rent.sh alarm <e-mail>   an e-mail at $40, $80 and $120 in a month
#   bash rent.sh start            rents the machine and starts the day; asks before it costs anything
#   bash rent.sh look             how far is it?
#   bash rent.sh fetch            brings the result here
#   bash rent.sh delete           deletes the machine, its disk, key and door
#   bash rent.sh check            looks in every region: does anything still run or cost money?
set -u
HERE="${AWS_REGION:-${AWS_DEFAULT_REGION:-}}"   # CloudShell's own region: its files (the machine's key) are kept per region
export TZ=Europe/Amsterdam AWS_PAGER="" AWS_DEFAULT_REGION="${FR_REGION:-eu-central-1}" AWS_REGION="${FR_REGION:-eu-central-1}"
TYPE="${FR_TYPE:-c6a.metal}"             # the same price and processors, smaller: FR_TYPE=c6a.32xlarge (64 cores)
REPO="${FR_REPO:-https://github.com/Fresing-nl/CAD-render-animation.git}"
OFF_AFTER_MIN=480                        # the machine switches itself off after 8 hours, whatever happens
DISK_GB=200
NAME=fr-rented-day
KEY="$HOME/.ssh/$NAME"
QUOTA=L-1216C47A                         # "Running On-Demand Standard (A, C, D, H, I, M, R, T, Z) instances", in threads

die() { echo; echo "STOPPED: $*"; exit 1; }
threads() { case "$TYPE" in *.metal|*.48xlarge) echo 192;; *.32xlarge) echo 128;; *.24xlarge) echo 96;; *.16xlarge) echo 64;; *) die "unknown size $TYPE";; esac; }
price() { case "$TYPE" in c6a.metal|c6a.48xlarge) echo 8.38;; c6a.32xlarge) echo 5.59;; c6a.16xlarge) echo 2.79;; *) echo "?";; esac; }

machines() {   # M = our machine(s): id state type address; "no answer" is never taken for "no machine"
  M=$(aws ec2 describe-instances --filters "Name=tag:Name,Values=$NAME" \
    "Name=instance-state-name,Values=pending,running,stopping,stopped,shutting-down" \
    --query 'Reservations[].Instances[].[InstanceId,State.Name,InstanceType,PublicIpAddress]' --output text) || die "Amazon did not answer: the same line again in a minute"
}

quota() { aws service-quotas get-service-quota --service-code ec2 --quota-code "$QUOTA" --query Quota.Value --output text 2>/dev/null | cut -d. -f1; }

limit() {
  local have want; have=$(quota); want=$(threads)
  [ -n "$have" ] && [ "$have" != None ] || have=0
  echo "Allowed now: $have threads. Needed: $want."
  if [ "$have" -ge "$want" ]; then echo "OK: nothing to ask, you can start the day."; return; fi
  if aws service-quotas list-requested-service-quota-change-history --service-code ec2 \
      --query "RequestedQuotas[?QuotaCode=='$QUOTA'].[Status,DesiredValue]" --output text 2>/dev/null | grep -Eq 'PENDING|CASE_OPENED'; then
    echo "Asked already, Amazon has not answered yet. Look again tomorrow with the same line."; return; fi
  aws service-quotas request-service-quota-increase --service-code ec2 --quota-code "$QUOTA" --desired-value "$want" \
    --query 'RequestedQuota.Status' --output text || die "Amazon refused the question (see above)"
  echo "ASKED. Amazon answers by e-mail, mostly within one or two days. The same line later shows whether it is allowed."
}

alarm() {
  local mail="${1:-}" acc
  case "$mail" in *@*.*) ;; *) die "type your e-mail address behind the word alarm";; esac
  acc=$(aws sts get-caller-identity --query Account --output text) || die "Amazon did not answer"
  aws budgets delete-budget --account-id "$acc" --budget-name "$NAME" >/dev/null 2>&1
  aws budgets create-budget --account-id "$acc" \
    --budget "{\"BudgetName\":\"$NAME\",\"BudgetLimit\":{\"Amount\":\"80\",\"Unit\":\"USD\"},\"TimeUnit\":\"MONTHLY\",\"BudgetType\":\"COST\",\"CostTypes\":{\"IncludeCredit\":false}}" \
    --notifications-with-subscribers "[$(for p in 50 100 150; do
      printf '%s{"Notification":{"NotificationType":"ACTUAL","ComparisonOperator":"GREATER_THAN","Threshold":%s,"ThresholdType":"PERCENTAGE"},"Subscribers":[{"SubscriptionType":"EMAIL","Address":"%s"}]}' \
        "$([ $p = 50 ] || echo ,)" "$p" "$mail"; done)]" || die "the alarm was not set (see above)"
  echo "ALARM SET: an e-mail to $mail at \$40, \$80 and \$120 in a month."
  echo "It comes hours late and stops nothing. What stops the machine is its own clock (8 hours)."
}

user_data() {   # what the machine does at its first start: FIRST its own clock, then the day
  cat <<U
#!/bin/bash
shutdown -h +$OFF_AFTER_MIN
echo "@reboot root grep -qx \$(cat /proc/sys/kernel/random/boot_id) /proc/sys/kernel/random/boot_id || /sbin/shutdown -h +45" > /etc/cron.d/fr-off   # woken again later: off after 45 minutes
echo 'DPkg::Lock::Timeout "600";' > /etc/apt/apt.conf.d/99fr
systemctl stop unattended-upgrades apt-daily.timer apt-daily-upgrade.timer
sudo -u ubuntu -H bash -c 'cd ~ && for i in 1 2 3 4 5; do git clone --shallow-since=2026-12-01 --single-branch --branch main $REPO fr && break; rm -rf fr; sleep 20; done; cd fr && nohup python3 tasks/0876/day.py all > ~/day.log 2>&1 &'
U
}

ubuntu_image() {
  aws ssm get-parameters --names /aws/service/canonical/ubuntu/server/24.04/stable/current/amd64/hvm/ebs-gp3/ami-id \
    --query 'Parameters[0].Value' --output text 2>/dev/null | grep '^ami-' ||
  aws ec2 describe-images --owners 099720109477 \
    --filters 'Name=name,Values=ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*' Name=state,Values=available \
    --query 'sort_by(Images,&CreationDate)[-1].ImageId' --output text | grep '^ami-'
}

door() {   # opens the machine's door (port 22) for this CloudShell only; prints the door's id
  local vpc="$1" sg ip
  sg=$(aws ec2 describe-security-groups --filters "Name=group-name,Values=$NAME" "Name=vpc-id,Values=$vpc" --query 'SecurityGroups[0].GroupId' --output text)
  case "$sg" in sg-*) ;; *) sg=$(aws ec2 create-security-group --group-name "$NAME" --description "rented day 0876a" --vpc-id "$vpc" --query GroupId --output text) || return 1;; esac
  ip=$(curl -fsS -m 20 https://checkip.amazonaws.com) || return 1
  aws ec2 authorize-security-group-ingress --group-id "$sg" --protocol tcp --port 22 --cidr "$ip/32" >/dev/null 2>&1   # there already: fine
  echo "$sg"
}

start() {
  local have ami vpc sg sub id ans
  machines; [ -z "$M" ] || die "there is a machine already: bash rent.sh look"
  have=$(quota); [ "${have:-0}" -ge "$(threads)" ] 2>/dev/null || die "Amazon allows ${have:-0} threads, $(threads) are needed. First: bash rent.sh limit"
  ami=$(ubuntu_image) || die "Ubuntu 24.04 not found"
  vpc=$(aws ec2 describe-vpcs --filters Name=is-default,Values=true --query 'Vpcs[0].VpcId' --output text)
  case "$vpc" in vpc-*) ;; *) die "this account has no default network in $AWS_REGION: send this line to the lead chat";; esac
  echo "Machine $TYPE in $AWS_REGION: about \$$(price) an hour, without VAT."
  echo "It switches itself off after $((OFF_AFTER_MIN / 60)) hours, or 15 minutes after the last test."
  read -r -p "Rent it now? Type yes and press Enter: " ans < "${FR_TTY:-/dev/tty}"
  [ "$ans" = yes ] || die "nothing was rented"
  machines; [ -z "$M" ] || die "there is a machine already (started in another window?): bash rent.sh look"
  mkdir -p "$HOME/.ssh"; chmod 700 "$HOME/.ssh"
  [ -f "$KEY" ] || ssh-keygen -q -t ed25519 -N "" -f "$KEY" || die "no key"
  aws ec2 delete-key-pair --key-name "$NAME" >/dev/null 2>&1
  aws ec2 import-key-pair --key-name "$NAME" --public-key-material "fileb://$KEY.pub" >/dev/null || die "the key was refused"
  sg=$(door "$vpc") || die "the door could not be made"
  user_data > "$HOME/$NAME.txt"
  for sub in $(aws ec2 describe-subnets --filters "Name=vpc-id,Values=$vpc" Name=default-for-az,Values=true --query 'Subnets[].SubnetId' --output text); do
    id=$(aws ec2 run-instances --image-id "$ami" --instance-type "$TYPE" --count 1 --key-name "$NAME" --subnet-id "$sub" \
      --security-group-ids "$sg" --associate-public-ip-address --instance-initiated-shutdown-behavior stop \
      --block-device-mappings "[{\"DeviceName\":\"/dev/sda1\",\"Ebs\":{\"VolumeSize\":$DISK_GB,\"VolumeType\":\"gp3\",\"Throughput\":500,\"Iops\":6000,\"DeleteOnTermination\":true}}]" \
      --tag-specifications "ResourceType=instance,Tags=[{Key=Name,Value=$NAME}]" "ResourceType=volume,Tags=[{Key=Name,Value=$NAME}]" \
      --user-data "file://$HOME/$NAME.txt" --query 'Instances[0].InstanceId' --output text) && break
    id=""; echo "(not free in this building, trying the next one)"
  done
  [ -n "$id" ] || die "no machine free. Nothing was rented. Try again in an hour, or send the lines above to the lead chat"
  echo; echo "RENTED: $id, $(date '+%H:%M'). The day runs by itself; you may close this window."
  echo "A machine this big needs 10 to 20 minutes to wake up. Then: bash rent.sh look"
}

reach() {   # sets ID STATE IP; the one machine there is
  machines; read -r ID STATE KIND IP <<< "$M" || true
  [ -n "${ID:-}" ] || die "there is no machine (deleted, or never rented). To be sure: bash rent.sh check"
}
on_it() { ssh -i "$KEY" -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR -o ConnectTimeout=15 "ubuntu@$IP" "$@"; }
open_door() { door "$(aws ec2 describe-instances --instance-ids "$ID" --query 'Reservations[0].Instances[0].VpcId' --output text)" >/dev/null || echo "(its door could not be opened for this window)"; }
working() { [ "$STATE" = running ] && [ "$KIND" = "$TYPE" ] && ! on_it 'test -f ~/day/DONE' 2>/dev/null; }   # the big machine, the day not done
wait_twice() { aws ec2 wait "$1" --instance-ids "$2" 2>/dev/null || aws ec2 wait "$1" --instance-ids "$2"; }   # Amazon's own wait ends after 10 minutes

look() {
  reach; echo "Machine $ID: $STATE"
  case "$STATE" in
    running) open_door
      on_it 'echo "goes off: $(date -d @$(( $(sed -n s/^USEC=//p /run/systemd/shutdown/scheduled) / 1000000 )) 2>/dev/null)"; grep -E "==|STOPPED" ~/day.log | tail -12; echo; cat ~/day/RESULT.txt 2>/dev/null; true' \
        || echo "It does not answer yet: a machine this big needs 10 to 20 minutes to wake up. Same line again later." ;;
    stopped) echo "It is off: only its disk costs money (about \$2 a day). Now: bash rent.sh fetch, then bash rent.sh delete" ;;
    *) echo "Look again in a few minutes." ;;
  esac
}

fetch() {
  local part=""
  reach
  if [ "$STATE" = stopping ]; then echo "It is switching off, one moment ..."; wait_twice instance-stopped "$ID" || die "still switching off: the same line again in 10 minutes"; STATE=stopped; fi
  if [ "$STATE" = stopped ]; then   # wake it up as a very small machine (cents): the result is on its disk
    echo "The machine is off. Waking it up as a small one (a few cents) ..."
    aws ec2 modify-instance-attribute --instance-id "$ID" --instance-type '{"Value":"t3a.medium"}' || die "could not make it small"
    aws ec2 start-instances --instance-ids "$ID" >/dev/null || die "could not wake it"
    aws ec2 wait instance-running --instance-ids "$ID"; reach
  fi
  open_door
  if working; then part=yes; fi
  for i in $(seq 1 "${FR_TRIES:-20}"); do
    on_it 'cat ~/day/day-result.tgz' > "$HOME/day-result.tgz.part" 2>/dev/null && [ -s "$HOME/day-result.tgz.part" ] && break
    [ "$i" = 1 ] && echo "Waiting for an answer ..."; sleep "${FR_WAIT:-15}"
  done
  tar -tzf "$HOME/day-result.tgz.part" >/dev/null 2>&1 || die "no result there yet: bash rent.sh look"
  mv "$HOME/day-result.tgz.part" "$HOME/day-result.tgz"
  tar -xzOf "$HOME/day-result.tgz" day/RESULT.txt
  if [ -n "$part" ]; then echo; echo "NOT FINISHED: the machine still works, this is only a part (day-result-part.tgz). Do NOT delete it. Later: bash rent.sh look"; mv "$HOME/day-result.tgz" "$HOME/day-result-part.tgz"; return 1; fi
  echo; echo "FETCHED: day-result.tgz is in this CloudShell. Download it (the sheet says how) BEFORE you delete the machine."
}

delete() {
  local ids sg ans why=""
  machines; ids=$(echo "$M" | cut -f1 | head -1)
  if [ -n "$ids" ]; then
    reach
    if [ ! -f "$HOME/day-result.tgz" ]; then why="The result was not fetched yet: after deleting it is gone."; fi
    if [ "$STATE" = running ] && [ "$KIND" = "$TYPE" ]; then open_door; if working; then why="The day is not finished: the machine still works."; fi; fi
    if [ -n "$why" ]; then
      echo "$why"; read -r -p "Delete it all the same? Type yes and press Enter: " ans < "${FR_TTY:-/dev/tty}"
      [ "$ans" = yes ] || die "nothing was deleted"
    fi
    aws ec2 terminate-instances --instance-ids "$ids" >/dev/null || die "Amazon refused to delete it: delete it by hand (the sheet says how)"
    echo "Deleting $ids ... (a big machine takes up to 15 minutes; it costs nothing any more)"
    wait_twice instance-terminated "$ids" || die "not gone yet: the same line again in 10 minutes"
  fi
  aws ec2 delete-key-pair --key-name "$NAME" >/dev/null 2>&1
  for sg in $(aws ec2 describe-security-groups --filters "Name=group-name,Values=$NAME" --query 'SecurityGroups[].GroupId' --output text); do
    aws ec2 delete-security-group --group-id "$sg" >/dev/null || echo "(its door stays for now - it costs nothing)"
  done
  check
}

look_in() {   # what costs money in one region, as lines "region: ..."; nothing when there is nothing
  local r="$1" out
  if out=$( { aws ec2 describe-instances --region "$r" --filters Name=instance-state-name,Values=pending,running,stopping,stopped --query 'Reservations[].Instances[].["machine",InstanceId,InstanceType,State.Name]' --output text &&
      aws ec2 describe-volumes --region "$r" --query 'Volumes[].["disk",VolumeId,Size,State]' --output text &&
      aws ec2 describe-snapshots --region "$r" --owner-ids self --query 'Snapshots[].["copy-of-a-disk",SnapshotId,VolumeSize]' --output text &&
      aws ec2 describe-addresses --region "$r" --query 'Addresses[].["address",PublicIp]' --output text; } 2>&1 ); then
    [ -z "$out" ] || printf '%s\n' "$out" | sed "s/^/$r: /"
  else echo "$r: NO ANSWER $(echo "$out" | tr '\n' ' ')"; fi
}

check() {
  local r i n=0 regions found
  regions=$(aws ec2 describe-regions --query 'Regions[].RegionName' --output text) || die "Amazon did not answer"
  for r in $regions; do n=$((n + 1)); done
  [ $n -gt 0 ] || die "Amazon did not answer"
  echo "Looking in all $n regions, about 3 minutes ..."
  found=$(i=0; for r in $regions; do look_in "$r" & i=$((i + 1)); [ $((i % 5)) -ne 0 ] || wait; done; wait)   # 5 at a time: CloudShell is small
  if [ -z "$found" ]; then echo "NOTHING RUNS: no machine, no disk, no copy, no address in $n regions."; return 0; fi
  echo "$found"
  if echo "$found" | grep -qv ': NO ANSWER'; then echo "THERE IS STILL SOMETHING (lines above)."
  else echo "NOT SURE: some regions gave no answer. The same line again."; fi
  return 1
}

[ -z "$HERE" ] || [ "$HERE" = "$AWS_REGION" ] || die "this window is in $HERE. Choose Europe (Frankfurt) top right, open CloudShell again there and paste the line again"
case "${1:-}" in
  limit|alarm|start|look|fetch|delete|check) c="$1"; shift; "$c" "$@" ;;
  *) sed -n '2,9p' "$0" | cut -c3-; exit 2 ;;
esac
