"""Gas flow through a running four-cylinder engine, its intake and its exhaust.

The pipes are one-dimensional (finite volumes, MUSCL-Hancock with an HLLC flux), the cylinders, ports and boxes
are single volumes, and valves and throttle are orifices. Numba makes a second of sound take about five seconds.
"""
import numpy as np
from numba import njit

R = 287.0
P0 = 101325.0
T0 = 295.0
RHO0 = P0/(R*T0)

# Rows of the result: four cylinder pressures, then the flow out of the tailpipe and out of the air intake (m3/s)
TAILPIPE, INTAKE = 4, 5


@njit(cache=True, fastmath=True, inline='always')
def orifice(pu, tu, pd, g):
    """Mass flow per effective area from stagnation (pu, tu) to pd <= pu."""
    r = pd/pu
    rc = (2.0/(g+1.0))**(g/(g-1.0))
    if r < rc:
        r = rc
    x = r**(1.0/g)
    v = 2.0*g/(g-1.0)*(x*x - x*r)
    if v <= 0.0:
        return 0.0
    # soften the infinite slope at zero pressure difference
    return pu/np.sqrt(R*tu)*np.sqrt(v)*min(1.0, (1.0-r)*400.0)


@njit(cache=True, fastmath=True, inline='always')
def hllc(rl, ul, pl, rr, ur, pr, g):
    cl = np.sqrt(g*pl/rl); cr = np.sqrt(g*pr/rr)
    # Pressure estimate -> wave speeds
    pm = 0.5*(pl+pr) - 0.125*(ur-ul)*(rl+rr)*(cl+cr)
    if pm < 0.0:
        pm = 0.0
    ql = 1.0 if pm <= pl else np.sqrt(1.0 + (g+1.0)/(2.0*g)*(pm/pl-1.0))
    qr = 1.0 if pm <= pr else np.sqrt(1.0 + (g+1.0)/(2.0*g)*(pm/pr-1.0))
    sl = ul - cl*ql; sr = ur + cr*qr
    el = pl/(g-1.0) + 0.5*rl*ul*ul; er = pr/(g-1.0) + 0.5*rr*ur*ur
    if sl >= 0.0:
        return rl*ul, rl*ul*ul+pl, ul*(el+pl)
    if sr <= 0.0:
        return rr*ur, rr*ur*ur+pr, ur*(er+pr)
    ss = (pr-pl + rl*ul*(sl-ul) - rr*ur*(sr-ur))/(rl*(sl-ul) - rr*(sr-ur))
    if ss >= 0.0:
        k = rl*(sl-ul)/(sl-ss)
        return (rl*ul + sl*(k-rl),
                rl*ul*ul+pl + sl*(k*ss - rl*ul),
                ul*(el+pl) + sl*(k*(el/rl + (ss-ul)*(ss + pl/(rl*(sl-ul)))) - el))
    k = rr*(sr-ur)/(sr-ss)
    return (rr*ur + sr*(k-rr),
            rr*ur*ur+pr + sr*(k*ss - rr*ur),
            ur*(er+pr) + sr*(k*(er/rr + (ss-ur)*(ss + pr/(rr*(sr-ur)))) - er))


@njit(cache=True, fastmath=True, inline='always')
def open_end(r, u, p, pv, tv, g):
    """Flux per area out of a pipe end (u > 0 leaves the pipe) into a still volume at (pv, tv), and its velocity."""
    c = np.sqrt(g*p/r)
    cp = g*R/(g-1.0)
    if u >= c:
        e = p/(g-1.0) + 0.5*r*u*u
        return r*u, r*u*u+p, u*(e+p), u
    re = r*(pv/p)**(1.0/g)
    ce = np.sqrt(g*pv/re)
    ue = u + 2.0/(g-1.0)*(c-ce)
    if ue >= 0.0:
        pe = pv
        if ue > ce:   # choked: sonic at the exit
            ce = (u + 2.0/(g-1.0)*c)*(g-1.0)/(g+1.0)
            ue = ce
            pe = p*(ce/c)**(2.0*g/(g-1.0))
            re = g*pe/(ce*ce)
        te = pe/(R*re)
        f = re*ue
        return f, f*ue+pe, f*(cp*te + 0.5*ue*ue), ue
    z = r*c
    v = max(0.0, (pv-p)/z - u)
    for _ in range(3):
        x = 1.0 - v*v/(2.0*cp*tv)
        pb = pv*x**(g/(g-1.0))
        f = p + z*(u+v) - pb
        d = z + pb/x*v/(R*tv)
        v -= f/d
    vmax = np.sqrt(2.0*g*R*tv/(g+1.0))*0.98
    v = min(max(v, 0.0), vmax)
    tb = tv - v*v/(2.0*cp)
    pb = pv*(tb/tv)**(g/(g-1.0))
    rb = pb/(R*tb)
    return -rb*v, rb*v*v+pb, -rb*v*cp*tv, -v


@njit(cache=True, fastmath=True)
def simulate(steps, dt, theta0, omega,                       # crank: angle at start (rad) and speed per step (rad/s)
             geo, valves, burn, cyc,                         # engine constants, valve tables, combustion, per-cycle variation
             start, n, dx, area, face, fric, damp, twall, htc, gam,   # pipes
             kind_l, arg_l, kind_r, arg_r,                   # what each pipe end is joined to
             volumes, throttle, port_v,                      # volumes: V, p, T per 0-D volume; throttle: from, to, area
             out):
    npipe = len(start)
    ncell = len(area)
    U0 = np.empty(ncell); U1 = np.empty(ncell); U2 = np.empty(ncell)
    r = np.empty(ncell); u = np.empty(ncell); p = np.empty(ncell)
    rL = np.empty(ncell); uL = np.empty(ncell); pL = np.empty(ncell)
    rR = np.empty(ncell); uR = np.empty(ncell); pR = np.empty(ncell)
    F0 = np.empty(ncell+npipe); F1 = np.empty(ncell+npipe); F2 = np.empty(ncell+npipe)
    for k in range(npipe):
        g = gam[k]
        for i in range(start[k], start[k]+n[k]):
            t = twall[i]
            p[i] = P0; u[i] = 0.0; r[i] = P0/(R*t)
            U0[i] = r[i]; U1[i] = 0.0; U2[i] = P0/(g-1.0)

    bore, stroke, rod, cr = geo[0], geo[1], geo[2], geo[3]
    ga = 0.25*np.pi*bore*bore; vd = ga*stroke; vc = vd/(cr-1.0); a = 0.5*stroke
    gcyl = geo[4]; twc = geo[5]; hc = geo[6]
    offs = geo[8:12]
    mc = np.empty(4); ec = np.empty(4); vold = np.empty(4); q_tot = np.zeros(4); th0 = np.zeros(4); dth = np.ones(4)
    xb = np.zeros(4); cyc_i = np.zeros(4, np.int64)
    ncyc = cyc.shape[1]
    # volumes: mass and energy
    nv = volumes.shape[0]
    mv = np.empty(nv); ev = np.empty(nv)
    for j in range(nv):
        mv[j] = volumes[j, 1]*volumes[j, 0]/(R*volumes[j, 2])
        ev[j] = volumes[j, 1]*volumes[j, 0]/(volumes[j, 3]-1.0)
    dmv = np.zeros(nv); dev = np.zeros(nv)
    pv = volumes[:, 1].copy(); tv = volumes[:, 2].copy()

    theta = theta0
    for c in range(4):
        th = (theta - offs[c]) % (4*np.pi)
        s = a*(1-np.cos(th)) + rod - np.sqrt(rod*rod - (a*np.sin(th))**2)
        vold[c] = vc + ga*s
        t = 400.0 if th < np.pi else 330.0
        pc = P0
        mc[c] = pc*vold[c]/(R*t); ec[c] = pc*vold[c]/(gcyl-1.0)
        cyc_i[c] = -1
    il = np.zeros(npipe)       # radiation inductance state per open end
    tab = valves.shape[1]
    cpc = gcyl*R/(gcyl-1.0)

    for step in range(steps):
        w = omega[step]
        theta += w*dt
        # ---- volumes -> state
        for j in range(nv):
            tv[j] = ev[j]*(volumes[j, 3]-1.0)/(mv[j]*R)
            pv[j] = mv[j]*R*tv[j]/volumes[j, 0]
            dmv[j] = 0.0; dev[j] = 0.0
        # ---- cylinders and valves
        for c in range(4):
            th = (theta - offs[c]) % (4*np.pi)
            s = a*(1-np.cos(th)) + rod - np.sqrt(rod*rod - (a*np.sin(th))**2)
            v = vc + ga*s
            pc = ec[c]*(gcyl-1.0)/v
            tc = pc*v/(mc[c]*R)
            # combustion
            deg = th*180.0/np.pi
            if deg > 690.0:
                deg -= 720.0
            if deg >= -30.0 and deg < 120.0:
                if xb[c] < 0.0:
                    # new cycle: fix the heat release from the trapped charge and this cycle's luck
                    cyc_i[c] = (cyc_i[c]+1) % ncyc
                    k = cyc_i[c]
                    q_tot[c] = mc[c]*burn[0]*cyc[c, k, 0]
                    th0[c] = burn[1] + cyc[c, k, 1]
                    dth[c] = burn[2]*cyc[c, k, 2]
                    xb[c] = 0.0
                if deg > th0[c]:
                    x = (deg-th0[c])/dth[c]
                    xn = 1.0 - np.exp(-5.0*x*x*x)
                    ec[c] += q_tot[c]*(xn-xb[c])
                    xb[c] = xn
            elif deg >= 120.0:
                xb[c] = -1.0
            # work and wall heat
            ec[c] -= pc*(v-vold[c])
            vold[c] = v
            sp = w*stroke/np.pi
            h = hc*(pc/1e5)**0.8*(0.6*sp+2.0)**0.8*(tc+1.0)**-0.53
            ec[c] -= h*(2*ga + 4.0*v/bore)*(tc-twc)*dt
            # valves
            ti = th/(4*np.pi)*tab
            i0 = int(ti) % tab; i1 = (i0+1) % tab; fr = ti-int(ti)
            for side in range(2):
                av = valves[side, i0]*(1-fr) + valves[side, i1]*fr
                if av <= 0.0:
                    continue
                j = int(port_v[side, c])
                pc = ec[c]*(gcyl-1.0)/v; tc = pc*v/(mc[c]*R)
                gj = volumes[j, 3]; cpj = gj*R/(gj-1.0)
                if pc > pv[j]:
                    md = av*orifice(pc, tc, pv[j], gcyl)*dt
                    mc[c] -= md; ec[c] -= md*cpc*tc
                    dmv[j] += md; dev[j] += md*cpj*tc
                else:
                    md = av*orifice(pv[j], tv[j], pc, gj)*dt
                    mc[c] += md; ec[c] += md*cpc*tv[j]
                    dmv[j] -= md; dev[j] -= md*cpj*tv[j]
            out[c, step] = pc
        # ---- throttle
        for j in range(throttle.shape[0]):
            i0 = int(throttle[j, 0]); i1 = int(throttle[j, 1]); av = throttle[j, 2]
            if pv[i0] < pv[i1]:
                i0, i1 = i1, i0
            gj = volumes[i0, 3]
            md = av*orifice(pv[i0], tv[i0], pv[i1], gj)*dt
            e = md*gj*R/(gj-1.0)*tv[i0]
            dmv[i0] -= md; dev[i0] -= e; dmv[i1] += md; dev[i1] += e

        # ---- pipes: reconstruct and predict half a step
        for k in range(npipe):
            g = gam[k]; h = 0.5*dt/dx[k]
            i0 = start[k]; i1 = i0+n[k]
            for i in range(i0, i1):
                r[i] = U0[i]
                u[i] = U1[i]/U0[i]
                p[i] = max((g-1.0)*(U2[i]-0.5*U1[i]*u[i]), 2000.0)
            for i in range(i0, i1):
                if i > i0 and i < i1-1:
                    d1 = r[i]-r[i-1]; d2 = r[i+1]-r[i]
                    dr = 0.0 if d1*d2 <= 0 else (1.0 if d1 > 0 else -1.0)*min(2*abs(d1), 2*abs(d2), 0.5*abs(d1+d2))
                    d1 = u[i]-u[i-1]; d2 = u[i+1]-u[i]
                    du = 0.0 if d1*d2 <= 0 else (1.0 if d1 > 0 else -1.0)*min(2*abs(d1), 2*abs(d2), 0.5*abs(d1+d2))
                    d1 = p[i]-p[i-1]; d2 = p[i+1]-p[i]
                    dp = 0.0 if d1*d2 <= 0 else (1.0 if d1 > 0 else -1.0)*min(2*abs(d1), 2*abs(d2), 0.5*abs(d1+d2))
                else:
                    dr = 0.0; du = 0.0; dp = 0.0
                rh = r[i] - h*(u[i]*dr + r[i]*du)
                uh = u[i] - h*(u[i]*du + dp/r[i])
                ph = p[i] - h*(g*p[i]*du + u[i]*dp)
                rL[i] = rh-0.5*dr; uL[i] = uh-0.5*du; pL[i] = ph-0.5*dp
                rR[i] = rh+0.5*dr; uR[i] = uh+0.5*du; pR[i] = ph+0.5*dp
            # interior faces: F[i+k+1] is the face right of cell i
            for i in range(i0, i1-1):
                f0, f1, f2 = hllc(rR[i], uR[i], pR[i], rL[i+1], uL[i+1], pL[i+1], g)
                a_ = face[i+k+1]
                F0[i+k+1] = f0*a_; F1[i+k+1] = f1*a_; F2[i+k+1] = f2*a_

        # ---- pipe ends
        for k in range(npipe):
            g = gam[k]
            i0 = start[k]; i1 = i0+n[k]-1
            # left end
            if kind_l[k] == 0:          # volume
                j = arg_l[k]
                f0, f1, f2, ue = open_end(r[i0], -u[i0], p[i0], pv[j], tv[j], g)
                a_ = face[i0+k]
                F0[i0+k] = -f0*a_; F1[i0+k] = f1*a_; F2[i0+k] = -f2*a_
                dmv[j] += f0*a_*dt
                dev[j] += f2*a_*dt*((volumes[j, 3]/(volumes[j, 3]-1.0))/(g/(g-1.0)))
            elif kind_l[k] == 2:        # fed by other pipes: their right ends fill this in below
                F0[i0+k] = 0.0; F1[i0+k] = p[i0]*face[i0+k]; F2[i0+k] = 0.0
        for k in range(npipe):
            g = gam[k]
            i0 = start[k]; i1 = i0+n[k]-1
            fi = i1+k+1
            a_ = face[fi]
            if kind_r[k] == 0:
                j = arg_r[k]
                f0, f1, f2, ue = open_end(r[i1], u[i1], p[i1], pv[j], tv[j], g)
                F0[fi] = f0*a_; F1[fi] = f1*a_; F2[fi] = f2*a_
                dmv[j] += f0*a_*dt
                dev[j] += f2*a_*dt*((volumes[j, 3]/(volumes[j, 3]-1.0))/(g/(g-1.0)))
            elif kind_r[k] == 1:        # open air, with the load of the air it pushes
                rad = np.sqrt(a_/np.pi)
                rr_ = 1.49*RHO0*343.0; ll = 0.61*rad*RHO0
                z = r[i1]*np.sqrt(g*p[i1]/r[i1])
                ue = (u[i1] + (p[i1]-P0 + rr_*il[k])/z)/(1.0+rr_/z)
                pe = P0 + rr_*(ue-il[k])
                il[k] += dt*(pe-P0)/ll
                f0, f1, f2, ue = open_end(r[i1], u[i1], p[i1], pe, T0, g)
                F0[fi] = f0*a_; F1[fi] = f1*a_; F2[fi] = f2*a_
                out[arg_r[k], step] = ue*a_
            elif kind_r[k] == 2:        # merges into the left end of pipe arg_r
                q = arg_r[k]; j0 = start[q]
                f0, f1, f2 = hllc(rR[i1], uR[i1], pR[i1], rL[j0], uL[j0], pL[j0], g)
                F0[fi] = f0*a_; F1[fi] = f1*a_; F2[fi] = f2*a_
                F0[j0+q] += f0*a_; F1[j0+q] += (f1-p[j0])*a_; F2[j0+q] += f2*a_
        # ---- update cells
        for k in range(npipe):
            g = gam[k]; cv = R/(g-1.0); cp = g*cv
            i0 = start[k]; i1 = i0+n[k]
            for i in range(i0, i1):
                s = dt/(area[i]*dx[k])
                fl = i+k; fr_ = fl+1
                U0[i] -= s*(F0[fr_]-F0[fl])
                U1[i] -= s*(F1[fr_]-F1[fl] - p[i]*(face[fr_]-face[fl]))
                U2[i] -= s*(F2[fr_]-F2[fl])
                if U0[i] < 0.02:
                    U0[i] = 0.02
                ui = U1[i]/U0[i]
                # friction and absorbing material
                k1 = fric[i]*abs(ui) + damp[i]
                U1[i] /= (1.0 + dt*k1)
                # wall heat: Reynolds analogy
                t = (U2[i]-0.5*U0[i]*ui*ui)/(U0[i]*cv)
                q = htc[i]*(abs(ui)+8.0)*U0[i]*cp*(twall[i]-t)
                U2[i] += dt*q
        # ---- update volumes
        for j in range(nv):
            mv[j] = max(mv[j]+dmv[j], 1e-9)
            ev[j] = max(ev[j]+dev[j], 1e-3)
