// Two projections of the same model samples, measured in metres from the ring.
const byId = id => document.getElementById(id)
const steel = '#9db1b8', gold = '#ffbf56', white = '#edf4f2', mud = '#a9815a'
function draw(walk) {
    const canvas = byId(walk ? 'travel' : 'cut')
    const ctx = canvas.getContext('2d')
    const clock = byId(walk ? 'step' : 'scoop')
    const mode = walk ? byId('direction').value : 'dig'
    const [dx, down, rail, front, rear, bite, landed, draft, ...pins] = poses[mode][clock.value]
    const seconds = Number(clock.value)/(walk ? 1 : 10)
    const phase = walk ? [[60,'Ease onto the water'],[120,'Lift the forward pair'],[210,'Move the hull'],[250,'Seat the forward pair'],[270,'Lift the rear foot'],[310,'Return the carriage'],[330,'Plant the rear foot'],[360,'Take the load'],[361,'Ready to dig']] :
        [[3,'Draw in'],[6,'Curl the bucket'],[12,'Lift clear'],[18,'Turn to port'],[21.2,'Empty into the hold'],[23,'Curl back'],[28,'Swing out'],[34,'Lower to the bed'],[35,'Ready for another cut']]
    byId(clock.id+'Value').textContent = seconds+' s · '+phase.find(([t])=>seconds<t)[1]
    ctx.fillStyle = '#102e39'
    ctx.fillRect(0,0,canvas.width,canvas.height)
    ctx.lineJoin = ctx.lineCap = 'round'
    let scale = walk ? 12.2 : 10.1
    function line(points, colour, width) {
        ctx.beginPath()
        points.forEach(([x,y],i) => i ? ctx.lineTo(x,y) : ctx.moveTo(x,y))
        ctx.strokeStyle = colour
        ctx.lineWidth = width
        ctx.stroke()
    }
    function box(x,y,w,h,colour) {
        ctx.fillStyle = colour
        ctx.fillRect(x,y,w,h)
    }
    function label(text,x,y) {
        ctx.font = '22px system-ui'
        ctx.fillStyle = white
        ctx.fillText(text,x,y)
    }
    function arm(origin,project,along=i=>pins[i],plan=false) {
        const points = [0,3,6,9].map(i=>[origin+along(i)*scale,project(i)])
        line([points[0],[(points[0][0]*2+points[1][0])/3,(points[0][1]*2+points[1][1])/3-(plan?0:10)],points[1]],gold,13)
        line(points.slice(1,3),gold,9)
        line(points.slice(2),bite>0 ? '#de9960' : white,16)
        for (const [x,y] of points.slice(0,3)) {
            ctx.beginPath()
            ctx.arc(x,y,3.8,0,2*Math.PI)
            ctx.fillStyle = '#142e37'
            ctx.fill()
        }
        return points[3]
    }
    if (!walk) {
        const origin = 545, centre = 336
        label('PLAN',15,30)
        box(origin-44.5*scale,centre-8.4*scale,48*scale,16.8*scale,steel)
        box(origin-30.7*scale,centre-45,54,90,white)
        box(origin-28*scale,centre-21.4*scale,56*scale,12*scale,'#2c8877')
        box(origin-16*scale,centre-20.4*scale,32*scale,10*scale,'#544737')
        for (const [x,y] of [[rail,0],[-9,-6.4],[-9,6.4]]) box(origin+x*scale-8,centre-y*scale-8,16,16,'#102e39')
        if (landed) {
            ctx.beginPath()
            ctx.arc(origin,centre-14.2*scale,scale*Math.cbrt(landed*1.79),0,Math.PI*2)
            ctx.fillStyle=mud
            ctx.fill()
        }
        arm(origin,i=>centre-scale*pins[i+1],i=>pins[i],true)
        label('Bucket   '+bite.toFixed(1)+' m³',20,69)
        label('Added to hold   '+landed.toFixed(1)+' m³',325,69)
        label('Barge draught   '+draft.toFixed(3)+' m',704,69)
        // A section along the arm as it slews. Only show the barge when the
        // working plane cuts across its hold at the dumping position.
        const ox=415, deck=615
        scale=13
        const sy=z=>deck-scale*z
        const sx=r=>ox+scale*r
        const bed=sy(-9)
        const radial=i=>Math.hypot(pins[i],pins[i+1])
        box(0,445,1040,323,'#0e2933')
        box(0,sy(-1.55),1040,bed-sy(-1.55),'#124d63')
        box(0,bed,1040,768-bed,'#70553d')
        for (let x=0;x<1040;x+=16) line([[x,bed],[x-11,bed+16]],mud,2)
        label('SECTION THROUGH THE ARM',16,479)
        label('Tooth above grade   '+(9+pins[11]).toFixed(2)+' m',16,525)
        box(sx(-4.3),deck,7.8*scale,2.9*scale,steel)
        box(sx(-3),sy(1.2),6*scale,1.2*scale,'#58737a')
        box(sx(-5),sy(3.2),7.8*scale,2.1*scale,gold)
        if (seconds>=18 && seconds<=23) {
            const floor=sy(-1.55-draft+.5), rim=sy(-1.55-draft+4.4)
            box(sx(9.4),floor,12*scale,.5*scale,steel)
            for (const r of [9.4,20.4]) box(sx(r),rim,scale,floor-rim,'#2c8877')
            const start=floor-1.68*.35*scale
            box(sx(10.4),start,10*scale,floor-start,mud)
            const radius=scale*Math.cbrt(landed*3/(.54*12*Math.sin(Math.PI/12)))
            const y=sx(14.2)
            ctx.beginPath()
            ctx.moveTo(y-radius,start)
            ctx.lineTo(y,start-.54*radius)
            ctx.lineTo(y+radius,start)
            ctx.fillStyle=mud
            ctx.fill()
            if (5-bite-landed>.001) {
                for (let i=1;i<12;i++) {
                    const u=i/12
                    box(sx(radial(9))*(1-u)+y*u,sy(pins[11])*(1-u*u)+(start-.54*radius)*u*u,6,6,mud)
                }
            }
        } else {
            // Disturbed strip. Stop removing the loose layer as the tool lifts.
            const end=Math.max(9.5,seconds<6?radial(9):9.5)
            box(sx(9.5),bed-.5*scale,(end-9.5)*scale,.5*scale,mud)
        }
        arm(ox,i=>sy(pins[i+2]),radial)
        label('Waterline',870,sy(-1.55)-10)
        label('Bed',870,bed-10)
    } else {
        const origin = 692+dx*scale, deck = 208+down*scale, bed = 208+9*scale
        box(0,208+1.55*scale,1040,100,'#124d63')
        box(0,bed,1040,30,'#70553d')
        for (let x=0;x<1040;x+=16) line([[x,bed],[x-11,bed+16]],mud,2)
        box(origin-44.5*scale,deck,48*scale,2.9*scale,steel)
        box(origin-30.7*scale,deck-58,64,58,white)
        box(origin-41.7*scale,deck-9,6.4*scale,9,'#51676d')
        for (const [x,bottom] of [[rail,rear],[-9,front]]) {
            const pos = origin+x*scale
            box(pos-7,deck-(bottom+24)*scale,14,24*scale,bottom-down < -9 ? gold : white)
            box(pos-17,deck-31,34,28,'#58737a')
        }
        arm(origin,i=>deck-scale*pins[i+2])
        label('SIDE',15,30)
        label('Hull   '+dx.toFixed(2)+' m',266,40)
        label('Rear guide   '+rail.toFixed(2)+' m',666,40)
        label('Gold feet hold the bed',666,89)
        label('Front pair seen together',666,122)
    }
}

for (const name of ['step','scoop']) {
    const slider = byId(name), button = byId(name+'Play')
    const walk = name==='step', caption = button.textContent
    let frame
    function stop() {
        cancelAnimationFrame(frame)
        frame = null
        button.textContent = caption
    }
    button.onclick = () => {
        if (frame) return stop()
        if (slider.value===slider.max) slider.value=0
        button.textContent='Pause'
        const rate = walk ? 12 : 10
        const start = performance.now()-slider.value*1000/rate
        function tick(now) {
            slider.value=Math.round((now-start)*rate/1000)
            draw(walk)
            if (slider.value===slider.max) stop()
            else frame=requestAnimationFrame(tick)
        }
        frame=requestAnimationFrame(tick)
    }
    slider.oninput = () => { stop(); draw(walk) }
    draw(walk)
}
byId('direction').onchange=()=>draw(true)
