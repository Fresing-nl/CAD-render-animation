# 0659 – sources: GitHub and Blender facts with their files (read 12 Dec 2026)

All read **12 Dec 2026** by the task's research subagent; the report's quotes were checked against these files. GitHub docs were read from their source, `https://raw.githubusercontent.com/github/docs/main/<path>`
(docs.github.com is blocked by the proxy). The pages are Liquid templates: `{% ifversion fpt or ghec %}` = github.com
Free/Team (fpt) or Enterprise Cloud (ghec). "Reusable X" = `data/reusables/X.md`, which the page pulls in.
Marking: **[docs]** = read in the source file. **[api]** = GitHub's OpenAPI description. **[code]** = actions/runner source.
**[snippet]** = web-search summary only, NOT verified.

---

## 1. Self-hosted runners on PUBLIC repositories – the security warning

- **[docs]** Reusable `actions/self-hosted-runner-security.md` (the WARNING shown on add-runners, manage-access and
  the enterprise getting-started page):
  > "We recommend that you only use self-hosted runners with private repositories. This is because forks of your public
  > repository can potentially run dangerous code on your self-hosted runner machine by creating a pull request that
  > executes the code in a workflow."
- **[docs]** `content/actions/reference/security/secure-use.md`, section "Hardening for self-hosted runners" (fpt/ghec text):
  > "Self-hosted runners for GitHub do not have guarantees around running in ephemeral clean virtual machines, and can
  > be persistently compromised by untrusted code in a workflow."
  > "As a result, self-hosted runners should almost never be used for public repositories on GitHub, because any user
  > can open pull requests against the repository and compromise the environment."
  > "… you should always be mindful that any user capable of invoking workflows has access to this environment."
  > "… there is no way to guarantee that a self-hosted runner only runs one job. Some jobs will use secrets as
  > command-line arguments which can be seen by another job running on the same runner, such as `ps x -w`."
- **[docs]** Reusable `actions/self-hosted-runner-public-repo-access.md` (on add-runners.md, under the organization
  section):
  > "For security reasons, public repositories can't use runners in a runner group by default, but you can override
  > this in the runner group's settings."
- **[docs]** Reusable `actions/workflow-run-approve-public-fork.md` (the fork-approval setting's own warning):
  > "If you are using self-hosted runners, potentially malicious user-controlled workflow code will execute
  > automatically if the user is allowed to bypass approval in the set approval policy or if the pull request is
  > approved."

## 2. Runner groups – selected repositories, selected workflows, "Allow public repositories", plan, UI path

- **Plan / who** – **[docs]** `content/actions/how-tos/manage-runners/self-hosted-runners/manage-access.md`, frontmatter:
  > "Enterprise accounts, organizations owned by enterprise accounts, and organizations using GitHub Team or GitHub Free
  > plans can create and manage additional runner groups using self-hosted runners."
  The section "Changing which **workflows** can access a runner group" sits inside `{% ifversion ghec or ghes %}`, so
  it is shown only in the Enterprise Cloud / Enterprise Server docs. **Selected workflows = Enterprise Cloud (or GHES)**,
  not Free/Team.
  **[docs]** `content/actions/concepts/runners/self-hosted-runners.md` (ghec/ghes only):
  > "Can be organized into groups to restrict access to specific workflows, organizations, and repositories."
- **UI path** – **[docs]** reusables `actions/runner-groups-org-navigation.md` + `actions/settings-ui/settings-actions-runner-groups.md`:
  organization main page → **Settings** → left sidebar **Actions** → **Runner groups** → click the group (or **New runner
  group**). Runners themselves: Settings → Actions → **Runners**.
- **Repositories** – **[docs]** reusable `actions/changing-repository-access-for-a-runner-group.md`:
  > "Under "Repository access," use the dropdown menu to click **Selected repositories**. … use the checkboxes to select
  > repositories that can access this runner group. … Click **Save group**."
- **Public repositories are off by default** – **[docs]** reusable `actions/runner-group-assign-policy-repo.md`:
  > "You can configure a runner group to be accessible to a specific list of repositories, or to all repositories in the
  > organization. By default, only private repositories can access runners in a runner group, but you can override this."
  **[docs]** checkbox name, in `content/admin/managing-github-actions-for-your-enterprise/getting-started-with-github-actions-for-your-enterprise/getting-started-with-self-hosted-runners-for-your-enterprise.md`
  (enterprise-level group):
  > "Optionally, to allow public repositories in the selected organizations to use runners in the group, select **Allow
  > public repositories**."
  **[api]** `POST /orgs/{org}/actions/runner-groups` (github/rest-api-description, api.github.com.json):
  `allows_public_repositories` – "Whether the runner group can be used by `public` repositories." **default: false**.
  `restricted_to_workflows` – "If `true`, the runner group will be restricted to running only the workflows specified in
  the `selected_workflows` array." default false. `selected_workflows` – "List of workflows the runner group should be
  allowed to run." `visibility` default `all`.
  (The exact label of the checkbox on the ORGANIZATION group page is not written in the org procedure; the enterprise
  procedure calls it "Allow public repositories". Not seen in the UI itself.)
- **Workflows, pinned to a ref** – **[docs]** reusable `actions/changing-workflow-access-for-a-runner-group.md`:
  > "Under **Workflow access**, select the dropdown menu and click **Selected workflows**. … Enter a comma separated list
  > of the workflows that can access the runner group. Use the full path, including the repository name and owner. Pin
  > non-reusable workflows to a branch. Pin reusable workflows to a branch, tag, or full SHA. For example:
  > `octo-org/octo-repo/.github/workflows/build.yml@v2, …deploy.yml@d6dc6c96…, monalisa/octo-test/.github/workflows/test.yml@main`.
  > Only jobs directly defined within the selected workflows will have access to the runner group."
  **[docs]** reusable `actions/runner-group-assign-policy-workflow.md`:
  > "It is best practice to fully qualify ambiguous refs. For example, instead of providing `main` as a ref, provide
  > `refs/heads/main`."
  **[docs]** reusable `actions/about-restricting-workflow-access-with-runner-groups.md`:
  > "You can configure a runner group to run either selected workflows or all workflows. For example, you might use this
  > setting to protect secrets that are stored on runners or to standardize deployment workflows by restricting a runner
  > group to run only a specific reusable workflow."
- Org-level control of repo-level runners – **[docs]** `content/organizations/managing-organization-settings/disabling-or-limiting-github-actions-for-your-organization.md`,
  "Limiting the use of self-hosted runners": Settings → Actions → General → "Runners": **All repositories / Selected
  repositories / Disabled** ("self-hosted runners cannot be created at the repository level").

## 3. Fork pull-request workflow approval (public repos)

- **[docs]** reusable `actions/workflows-from-public-fork-setting.md` (used on the repo AND the org page):
  > "Under **Approval for running fork pull request workflows from contributors**, choose which subset of users will
  > require approval …"
  > * "**Require approval for first-time contributors who are new to GitHub**. Only users who are both new on GitHub and
  >   who have never had a commit or pull request merged into this repository will require approval to run workflows."
  > * "**Require approval for first-time contributors**. Only users who have never had a commit or pull request merged
  >   into this repository will require approval to run workflows."
  > * "**Require approval for all external contributors** All users that are not a member or owner of this repository
  >   and not a member of the organization will require approval to run workflows."
  > WARNING: "When requiring approvals only for first-time contributors (the first two settings), a user that has had any
  > commit or pull request merged into the repository will not require approval. A malicious user could meet this
  > requirement by getting a simple typo or other innocuous change accepted …"
- Default – **[docs]** reusable `actions/workflow-run-approve-public-fork.md`: "By default, all first-time contributors
  require approval to run workflows." and "Workflows triggered by `pull_request_target` events are run in the context of
  the base branch. … will always run, regardless of approval settings."
- Where – **[docs]** repo: `content/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository.md`,
  "Controlling changes from forks to workflows in public repositories": repo → Settings → Actions → General;
  "Modifying this setting overrides the configuration set at the organization or enterprise level."
  Org: `…/disabling-or-limiting-github-actions-for-your-organization.md`, "Configuring required approval for workflows
  from public forks": org Settings → Actions → General; "overrides the configuration set at the enterprise level."
- **[docs]** `content/actions/how-tos/manage-workflow-runs/approve-runs-from-forks.md`: "Workflow runs that have been
  awaiting approval for more than 30 days expire and are marked as failed."

## 4. Ephemeral and just-in-time (JIT) runners

- **[docs]** `content/actions/reference/runners/self-hosted-runners.md`, "Ephemeral runners for autoscaling":
  > "GitHub recommends implementing autoscaling with ephemeral self-hosted runners; autoscaling with persistent
  > self-hosted runners is not recommended. In certain cases, GitHub cannot guarantee that jobs are not assigned to
  > persistent runners while they are shut down. With ephemeral runners, this can be guaranteed because GitHub only
  > assigns one job to a runner."
  > "… you can use automation to provide a clean environment for each job. This helps limit the exposure of any
  > sensitive resources from previous jobs, and also helps mitigate the risk of a compromised runner receiving new jobs."
  > "To add an ephemeral runner …, include the `--ephemeral` parameter when registering your runner using `config.sh`.
  > … The GitHub Actions service will then automatically de-register the runner after it has processed one job. You can
  > then create your own automation that wipes the runner after it has been de-registered."
  WARNING there: ephemeral runners' log files "must be forwarded to an external log storage solution".
- **[docs]** `content/actions/reference/security/secure-use.md`, "Using just-in-time runners":
  > "To improve runner registration security, you can use the REST API to create ephemeral, just-in-time (JIT) runners.
  > These self-hosted runners perform at most one job before being automatically removed from the repository,
  > organization, or enterprise."
  > NOTE: "Re-using hardware to host JIT runners can risk exposing information from the environment. Use automation to
  > ensure the JIT runner uses a clean environment."  Start: `./run.sh --jitconfig ${encoded_jit_config}`
- **[api]** `POST /repos/{owner}/{repo}/actions/runners/generate-jitconfig` and `POST /orgs/{org}/actions/runners/generate-jitconfig`:
  "Generates a configuration that can be passed to the runner application at startup." Repo: "The authenticated user must
  have admin access to the repository. OAuth tokens and personal access tokens (classic) need the `repo` scope." Org:
  admin access to the org, `admin:org` scope. Body **required: `name`, `runner_group_id`, `labels`** (labels: min 1,
  max 100 custom labels); optional `work_folder`.
- **[docs]** reusable `actions/self-hosted-runner-auto-removal.md`: "A self-hosted runner is automatically removed from
  GitHub if it has not connected to GitHub Actions for more than 14 days. An ephemeral self-hosted runner is
  automatically removed … for more than 1 day."
- **[code]** actions/runner `src/Runner.Listener/Runner.cs` help text: `--ephemeral  Configure the runner to only take
  one job and then let the service un-configure the runner after the job finishes (default false)`; `--once` prints
  "Warning: '--once' is going to be deprecated in the future, please consider using '--ephemeral'".

## 5. Queue time, execution limits, timeout-minutes

- **[docs]** `content/actions/reference/limits.md`, table rows "Self-hosted":
  > "Job execution time | 5 days | Each job in a workflow can run for up to 5 days of execution time. If a job reaches
  > this limit, the job is terminated and fails."
  > "Job queue time | 24 hours | A job can be in the queue for 24 hours before it is automatically cancelled."
  Also: "Workflow run time | 35 days / workflow run". (GitHub-hosted: job execution 6 hours.)
- **[docs]** `content/actions/reference/runners/self-hosted-runners.md`, "Routing precedence":
  > "If GitHub doesn't find an online and idle runner that matches the job's `runs-on` labels and groups, then the job
  > will remain queued until a runner comes online." "If the job remains queued for more than 24 hours, the job will
  > fail." "If the runner doesn't pick up the assigned job within 60 seconds, the job is re-queued …"
- **[docs]** `content/actions/reference/workflows-and-actions/workflow-syntax.md`:
  `jobs.<job_id>.timeout-minutes`: "The maximum number of minutes to let a job run before GitHub automatically cancels
  it. Default: 360". "If the timeout exceeds the job execution time limit for the runner, the job will be canceled when
  the execution time limit is met instead." NOTE: "The `GITHUB_TOKEN` expires when a job finishes or after a maximum of
  24 hours. For self-hosted runners, the token may be the limiting factor if the job timeout is greater than 24 hours."
  `jobs.<job_id>.steps[*].timeout-minutes`: "Maximum: 360 for both GitHub-hosted and self-hosted runners." (a single
  STEP cannot run longer than 6 h).
- `concurrency` – **[docs]** reusable `actions/actions-group-concurrency.md` (classic text): "there can be at most one
  running and one pending job in a concurrency group at any time … Any existing `pending` job or workflow in the same
  concurrency group … will be canceled". Newer feature (`actions-nga`): `queue: max` = "Up to 100 jobs or workflow runs
  can be `pending`"; cannot combine with `cancel-in-progress: true`. (Whether `actions-nga` is live on github.com was not
  checked – it is a feature flag in the docs.)

## 6. Windows service, network (outbound 443 only), hosts

- **[docs]** `content/actions/how-tos/manage-runners/self-hosted-runners/configure-the-application.md` (Windows):
  > "Configuring the self-hosted runner application as a service on Windows is part of the application configuration
  > process. If you have already configured the self-hosted runner application but did not choose to configure it as a
  > service, you must remove the runner from GitHub and re-configure the application."
  Manage with `Start-Service "actions.runner.*"`, `Get-Service`, `Stop-Service`, `Remove-Service`, or the Windows
  **Services** app.
- **[code]** actions/runner `src/Runner.Listener/Runner.cs` (config help):
  `--runasservice   Run the runner as a service`; `--windowslogonaccount string   Account to run the service as. Requires
  runasservice`; `--windowslogonpassword string  Password for the service account. Requires runasservice`; example
  `config.cmd --url <url> --token <token> --runasservice`.
  `src/Runner.Listener/Configuration/WindowsServiceControlManager.cs` line ~42: `// We use NetworkService as default
  account for actions runner` → `GetDefaultServiceAccount()`; the installer grants "Logon As Service" and file
  permissions on the runner and work folders to the chosen account. (The GitHub docs pages read do not name NETWORK
  SERVICE; the source code does.)
- **[docs]** `content/actions/reference/runners/self-hosted-runners.md`, "Requirements for communication with GitHub"
  (fpt/ghec):
  > "The host machine must have appropriate network access with at least 70 kilobits per second upload and download speed."
  > "The host machine must be able to make outbound HTTPS connections over port 443."
  **[docs]** reusable `actions/self-hosted-runner-ports-protocols.md`: "The connection between self-hosted runners and
  GitHub is over HTTPS (port 443)." (No inbound port is named anywhere for github.com; inbound is only mentioned for GHES.)
- Hosts – **[docs]** reusable `actions/runner-essential-communications.md`:
  essential: `github.com`, `api.github.com`, `*.actions.githubusercontent.com`; downloading actions:
  `codeload.github.com`; summaries/logs/artifacts/caches: `results-receiver.actions.githubusercontent.com`,
  `*.blob.core.windows.net`; runner version updates: `objects.githubusercontent.com`,
  `objects-origin.githubusercontent.com`, `github-releases.githubusercontent.com`,
  `github-registry-files.githubusercontent.com`; OIDC: `*.actions.githubusercontent.com`; Packages/containers:
  `*.pkg.github.com`, `pkg-containers.githubusercontent.com`, `ghcr.io`; LFS: `github-cloud.githubusercontent.com`,
  `github-cloud.s3.amazonaws.com`; Dependabot: `dependabot-actions.githubapp.com`; release assets:
  `release-assets.githubusercontent.com`. Network check: `config --check` (monitor-and-troubleshoot.md).

## 7. Runner auto-update and the update deadline

- **[docs]** `content/actions/reference/runners/self-hosted-runners.md`, "Communication":
  > "When a new version is released, the runner application automatically updates itself when a job is assigned to the
  > runner, or within a week of release if the runner hasn't been assigned any jobs."
  "Runner software updates": "By default, self-hosted runners will automatically perform a software update whenever a
  new version of the runner software is available." `--disableupdate` turns it off.
  > "If you disable automatic updates, you must update your runner version within **63** days of a newer version being
  > made available." (fpt/ghec: 63; GHES: 30)
  **[docs]** reusable `actions/self-hosted-runner-update-warning.md`: "If you do not update your runner within 63 days of
  a new major, minor, or patch version becoming available, the GitHub Actions service will not assign jobs to it. If a
  critical security update is required, the service will not assign jobs until the runner is updated."
  REST "runner version end-of-life schedule" endpoints: `registration_deprecates_at`, `runtime_deprecates_at`.
  → The "30 days" figure is the **GHES** value; for github.com / Enterprise Cloud the docs now say **63 days**.
- **[docs]** monitor-and-troubleshoot.md: "the self-hosted runner will not be able to process jobs if it falls below a
  certain version threshold … this process does not include any updates to the operating system or other software".

## 8. `schedule` on default branch, forks, GITHUB_TOKEN for forks

- **[docs]** `content/actions/reference/workflows-and-actions/events-that-trigger-workflows.md`, `schedule`:
  `GITHUB_SHA` = "Last commit on default branch", `GITHUB_REF` = "Default branch"; notes:
  > "Scheduled workflows will only run on the default branch."
  > "In a public repository, scheduled workflows are automatically disabled when no repository activity has occurred in
  > 60 days."
  > (reusable `actions/schedule-delay.md`) "The `schedule` event can be delayed during periods of high loads … High load
  > times include the start of every hour. If the load is sufficiently high enough, some queued jobs may be dropped."
  > (reusable `actions/branch-requirement.md`) "This event will only trigger a workflow run if the workflow file exists
  > on the default branch."
- Forks – **[docs]** reusable `developer-site/pull_request_forked_repos_link.md`:
  > "Workflows don't run in forked repositories by default. You must enable GitHub Actions in the **Actions** tab of the
  > forked repository."
  > "With the exception of `GITHUB_TOKEN`, secrets are not passed to the runner when a workflow is triggered from a
  > forked repository. The `GITHUB_TOKEN` has read-only permissions in pull requests from forked repositories."
  (A fork's own scheduled run would run on the FORK's runners, not on the parent's org runner groups – inference, not a
  quoted statement.)
- **[docs]** org page: default `GITHUB_TOKEN` permissions on Enterprise Cloud: "the setting is inherited from what is
  configured in the enterprise settings."

## 9. Billing – self-hosted minutes are free

- **[docs]** reusable `billing/compute-allowance-model.md` (used on `content/billing/concepts/product-billing/github-actions.md`):
  > "The following usage remains free independently and does not reduce the included compute usage:
  > * Standard GitHub-hosted runners in public repositories. …
  > * Self-hosted runners."
- **[docs]** `content/actions/concepts/runners/self-hosted-runners.md`: "Are free to use with GitHub Actions, but you are
  responsible for the cost of maintaining your runner machines."

## 10. Labels

- **[docs]** `content/actions/how-tos/manage-runners/self-hosted-runners/use-in-a-workflow.md`, "Using default labels":
  > "`self-hosted`: Default label applied to self-hosted runners." "`linux`, `windows`, or `macOS`: Applied depending on
  > operating system." "`x64`, `ARM`, or `ARM64`: Applied depending on hardware architecture."
  > "To create individual self-hosted runners without the default labels, pass the `--no-default-labels` flag".
  Custom example: `runs-on: [self-hosted, linux, x64, gpu]`.
- **[docs]** reusable `actions/self-hosted-runner-labels-runs-on.md`: "we recommend providing an array of labels that
  begins with `self-hosted` (this must be listed first) … jobs will be queued on runners that have all the labels that
  you specify."
- **[docs]** `…/self-hosted-runners/apply-labels.md`: custom labels at repository, organization and enterprise level;
  "Labels are case-insensitive." Jobs can also target a group (`runs-on: group: …`, link to choose-the-runner-for-a-job).
- **[code]** config help: `--labels string  Custom labels that will be added to the runner. This option is mandatory if
  --no-default-labels is used.` / `--no-default-labels  Disables adding the default labels: 'self-hosted,{Platform},{Arch}'`.

## 11. Blender 5.2 LTS manual – Cycles GPU rendering

Source: **[docs]** https://docs.blender.org/manual/en/5.2/render/cycles/gpu_rendering.html – page title "GPU Rendering -
Blender 5.2 LTS Manual", "Last updated on 2026-12-12". (The `latest` URL is the **5.3** manual; its only difference is an
added "DLSS Viewport Denoising" section: CUDA/OptiX, compute capability 7.5+, driver 590+, viewport only.)
- CUDA: "supported on Windows and Linux and requires a NVIDIA graphics cards with compute capability 5.0 and higher."
- OptiX: "… compute capability 5.0 and higher and a driver version of at least 575." "GPU acceleration for
  OpenImageDenoise is available for compute capability 7.0 and higher, which includes all NVIDIA RTX cards."
- HIP: "supported on Windows and Linux and requires a AMD graphics card with the RDNA1 architecture or newer. Both
  discrete GPUs and APUs are supported." Listed: "Radeon RX 5000 Series; Radeon RX 6000 Series and Radeon Pro W6000
  Series; Radeon RX 7000 Series and Radeon Pro W7000 Series; Radeon RX 9000 Series". "Minimum driver versions: Windows:
  Radeon Software 24.9.1 or Radeon PRO Software 24.Q4; Linux: Radeon Software 24.30 or ROCm HIP Runtime 6.3".
  "Hardware ray-tracing support … is supported on Radeon RX 6000 and newer." "GPU accelerated denoising is available on
  discrete Radeon RX 6000 and newer GPUs on Linux, and discrete Radeon RX 7000 and newer GPUs on Windows." (No Vega/GCN.)
- oneAPI: "supported on Windows and Linux and requires an Intel® Arc™ graphics card with the Xe HPG architecture.
  Hardware acceleration for ray-tracing and denoising is supported. Supported GPUs include: Intel® Arc™ A-Series, Intel®
  Arc™ B-Series. Minimum driver versions: Windows: Intel Graphics Driver XX.X.101.5518; Linux: intel-level-zero-gpu
  package 1.3.27642, typically available through the intel-compute-runtime package XX.XX.34666.3". "GPU accelerated
  denoising is available on all supported GPUs."
  → **Intel UHD 750 (Rocket Lake, Xe-LP) is not Arc / not Xe-HPG: NOT a Cycles GPU device.** The i5-11600K iGPU can only
  draw the viewport; Cycles would render on the CPU. (Inference from the list; the page does not name iGPUs.)
- Metal: Apple Silicon, macOS 13.0+.
- Limitations: "Path Guiding is not supported on any GPU." "Open Shading Language is only supported for OptiX".
- FAQ (relevant to a desktop also used for display): "If a GPU is used for both display and rendering, Windows has a
  limit on the time the GPU can do render computations. … the only real solution is to use separate graphics cards for
  display and rendering." "With CUDA, OptiX, HIP and Metal devices, if the GPU memory is full Blender will automatically
  try to use system memory." (oneAPI not in that list.)
- Linux vs Windows: every backend above (CUDA, OptiX, HIP, oneAPI) is listed as "Windows and Linux"; the only
  difference stated is AMD GPU denoising (RX 6000+ on Linux, RX 7000+ on Windows) and the driver names.

## 12. Blender system requirements (viewport / EEVEE)

- **[snippet]** blender.org/download/requirements (via search, page not opened): minimum GPU "2 GB VRAM with OpenGL
  4.3"; recommended "8 GB VRAM"; Intel "Broadwell architecture and newer"; "they can only officially support those used
  by active developers"; Blender 3.6 still supported OpenGL 3.3 on Windows. Third-party sites (myarchitectai,
  renderahouse) add "Vulkan 1.3" as an alternative for 5.x – unverified.
- **[docs, stale]** Blender 5.2 manual, `troubleshooting/gpu/windows/intel.html`: "Blender uses OpenGL for the 3D
  Viewport and user interface." and "This means your graphics card and driver do not have the minimum required OpenGL
  3.3 version needed by Blender." – the 3.3 figure is outdated text (the requirements page says 4.3); do not cite it as
  the requirement.
- **[snippet]** Vulkan: 5.0 improved the Vulkan viewport backend (Phoronix); "if Vulkan support is not available Blender
  will revert back to OpenGL" (Blender Artists post); **5.3 (Nov 2026) made Vulkan the default GPU backend on Linux and
  Windows** (Phoronix/Slashdot, Linux Journal headlines). So **5.2 LTS still defaults to OpenGL** – snippet only.
- **[snippet]** Intel ark, i5-11600K (intel.com SKU 212275): processor graphics "Intel UHD Graphics 750", 32 EUs, max
  dynamic 1.30 GHz, "DirectX Support 12.1", "OpenGL Support 4.5" (Intel's API table: 4.6). → meets the OpenGL 4.3
  minimum on paper; VRAM is shared system memory (no dedicated 2 GB) – not verified against Blender's wording.

## 13. Blender 5.0 / 5.1 / 5.2 release notes – GPU changes

- developer.blender.org is **blocked** (proxy 403); the GitHub mirror of the developer docs was not reachable. Only
  **[snippet]**:
  - 5.0 (Nov 2025): raised minimum requirements and dropped some older GPUs/drivers; Cycles NVIDIA minimum compute
    capability 5.0 (GeForce 900+), AMD RDNA1 and Intel Arc unchanged (Blender Artists post); better Vulkan viewport,
    HDR on Wayland (Phoronix).
  - 5.1: "AMD GPU Ray-Tracing By Default" (HIP-RT) (Phoronix headline); more stable Vulkan.
  - 5.2 LTS: released 14 July 2026, supported until July 2028; Cycles texture cache, Thin Wall mode (cgchannel,
    80.lv, Phoronix) – no GPU-support change found.
  - 5.3: Vulkan default (Linux, Windows; not Windows on ARM); DLSS ray-reconstruction viewport denoising (5.3 manual
    confirms DLSS section **[docs]**).

## Extra: i5-11600K vs 11600KF; Intel iGPU driver status

- **[snippet]** intel.com SKU 212276 (i5-11600KF) and retailers: **no processor graphics** – a discrete GPU is required
  for display. Intel support article 000027144 lists boxed CPUs without processor graphics.
- **[snippet]** Intel support article 000101986: 11th–14th Gen Core processor graphics (incl. Rocket Lake) moved to
  **legacy support** (~19 Sep 2025): "only critical fixes and security vulnerabilities will be addressed in quarterly
  driver releases". Latest listed driver 32.0.101.7080 (7 Nov 2025) for Tiger Lake / Rocket Lake.

## 14. Runner group "selected workflows": tag or SHA instead of a branch?

- **[docs]** reusables `actions/changing-workflow-access-for-a-runner-group.md` and `actions/runner-group-assign-policy-workflow.md`:
  > "Use the full path, including the repository name and owner. **Pin non-reusable workflows to a branch. Pin reusable
  > workflows to a branch, tag, or full SHA.**"
  > example: `octo-org/octo-repo/.github/workflows/build.yml@refs/tags/v2, octo-org/octo-repo/.github/workflows/deploy.yml@d6dc6c96df4f32fa27b039f2084f576ed2c5c2a5, monalisa/octo-test/.github/workflows/test.yml@refs/heads/main`
  > "It is best practice to fully qualify ambiguous refs. For example, instead of providing `main` as a ref, provide
  > `refs/heads/main`." "Only jobs directly defined within the selected workflows will have access to the runner group."
  → A plain (non-reusable) `box.yml` triggered by schedule/dispatch: **branch only** (`@refs/heads/main`). To pin to a
  tag or full SHA, the jobs must live in a **reusable workflow** (`on: workflow_call`), and per "only jobs directly
  defined within the selected workflows" the selected entry is then that reusable workflow file@SHA. (How GitHub matches
  a reusable workflow called from a caller was not further documented in the pages read.)

## 15. Push rulesets ("Restrict file paths") – availability and bypass

- **[docs]** reusable `gated-features/repo-rules.md`:
  > "Rulesets are available in public repositories with GitHub Free and GitHub Free for organizations, and in public and
  > private repositories with GitHub Pro, GitHub Team, and GitHub Enterprise Cloud."
  > (ghec text) "**Push rulesets are available for the GitHub Enterprise Cloud plan in internal and private
  > repositories**, forks of repositories that have push rulesets enabled, and organizations in your enterprise."
  > (fpt text) "Push rulesets are available for the GitHub Team plan in internal and private repositories, and forks of
  > repositories that have push rulesets enabled."
- **[docs]** reusable `repositories/push-rulesets-overview.md`: "With push rulesets, you can block pushes to a **private
  or internal repository** and that repository's entire fork network based on file extensions, file path lengths, file
  and folder paths, and file sizes." "**Restrict file paths:** Prevent commits that include changes in specified file
  paths from being pushed." (fnmatch syntax, e.g. `test/docs/pushrules.md`). `…/managing-rulesets/creating-rulesets-for-a-repository.md`:
  "You can create a push ruleset for private or internal repositories."
  `…/available-rules-for-rulesets.md` "Restrict file paths": "Limit is 200 entries and up to 200 characters in each entry."
  → **Not available for a public repository**, even on Enterprise Cloud.
- Bypass – **[docs]** reusable `repositories/rulesets-bypass-step.md`: "You can grant certain roles, teams, or apps
  bypass permissions … The following are eligible for bypass access: Repository admins, organization owners, and
  enterprise owners; The maintain or write role, or custom repository roles based on the write role; Teams, excluding
  secret teams; Enterprise teams, enterprise apps, and enterprise roles (public preview) [ghec]; GitHub Apps; Dependabot;
  Copilot cloud agent [ghec]." → **individual users are not in the list**; a single person is given bypass through a
  role or a (one-person) team. Push-ruleset bypass is inherited by the fork network: "the only users who can bypass this
  ruleset for any repository in this repository's entire fork network are the users who can bypass this ruleset in the
  root repository."
- Alternative that IS available on public repos (**[docs]** available-rules-for-rulesets.md, "Require a pull request
  before merging"): "Optionally, you can choose to require reviews from code owners. If you do, any pull request that
  modifies content with a code owner must be approved by that code owner before the pull request can be merged into the
  protected branch." (branch ruleset + CODEOWNERS for `.github/workflows/`) – listed as an option, not evaluated.
