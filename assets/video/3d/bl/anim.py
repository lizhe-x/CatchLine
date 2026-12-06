# 照搬 CouchShip（PocketPane/assets/video/team/bl/anim.py），没改。
# 动画小工具：关键帧、缓动、弹一下。画面只由 t 决定。
import math
def clamp(x, a=0., b=1.): return a if x < a else b if x > b else x
def lerp(a, b, k): return tuple(lerp(x, y, k) for x, y in zip(a, b)) if isinstance(a, (tuple, list)) else a+(b-a)*k
EASE = {
    'lin': lambda k: k, 'io': lambda k: .5-.5*math.cos(math.pi*k), 'in': lambda k: k*k*k, 'out': lambda k: 1-(1-k)**3, 'io3': lambda k: 4*k**3 if k < .5 else 1-(-2*k+2)**3/2,
    'back': lambda k: 1+2.4*(k-1)**3+1.4*(k-1)**2, 'hold': lambda k: 0.,
    'spring': lambda k: 1-math.exp(-6.2*k)*math.cos(11*k), 'bounce': lambda k: 1-abs(math.cos(k*math.pi*2.5))*(1-k)**2,
}
def kf(t, *keys):
    """kf(t, (0, a), (1, b), (2, c, 'back'))：在时间点之间走，第三项是走到这个点用的缓动"""
    if t <= keys[0][0]: return keys[0][1]
    for p, q in zip(keys, keys[1:]):
        if t < q[0]: return lerp(p[1], q[1], EASE[q[2] if len(q) > 2 else 'io']((t-p[0])/(q[0]-p[0])))
    return keys[-1][1]
def pop(t, t0, d=.5): return 0. if t <= t0 else EASE['spring'](clamp((t-t0)/d)) if t < t0+d else 1.
def ramp(t, a, b, e='io'): return EASE[e](clamp((t-a)/(b-a)))
def h1(n):
    s = math.sin(n*127.1+311.7)*43758.5453; return s-math.floor(s)
def wob(t, seed=0, f=1.):
    """平滑的随机晃动，-1～1"""
    x = t*f+seed*17.3; i = math.floor(x); u = x-i; u = u*u*(3-2*u); return (h1(i+seed*7)*(1-u)+h1(i+1+seed*7)*u)*2-1
def blink(t, seed=0, every=3.1):
    """隔几秒眨一下眼"""
    x = t+h1(seed+3)*every; k = x % every; return clamp(1-abs(k-.09)/.075) if k < .18 else 0.
def add(a, b): return tuple(x+y for x, y in zip(a, b))
def wrapf(f, t, period, fps=30):
    """循环移动（飘的花瓣、往后退的桥架）：f(t) 是不换圈的位置。换圈只发生在两格之间，动态模糊才不会拉出一条横贯画面的影子"""
    return f(t)-math.floor(f(round(t*fps)/fps)/period)*period
