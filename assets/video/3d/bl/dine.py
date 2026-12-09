# 餐厅这一段（第五版 A4～A8：r_open → r_talk → r_say → r_back → r_reply）共用的钟和 Lin、Sam 的动作，照 bl/meet.py 的写法。
# 第五版：餐厅整场是「面对面」的一来一回。几个镜头背靠背接起来，片子的钟和会话的钟一比一往前走：Lin、Sam 的姿势、菜单、手机屏幕、
# Lin 按屏幕的手都只按「会话的毫秒」算，切镜头时人不跳。
# 时刻（第五版 2.1～2.3）：a = 语音 voice/F-zh.wav（或 F-es.wav）第 0 秒；s、e = R1 LF R2 的开口、说完（语音的 json，所有语言一样：LF 是固定格）；
#   负责人动手的四个时刻 tap_mode、tap_listen、hold_down、hold_up：实录的 manifest.ui 有就用它，没有就用语音 json 的 cues；
#   SPEAK0、SPEAK1 = 手机开始读、读完，PULL = d(R2)+0.6：都从 3d/timeline.json 的 restaurant 来（主版实录定的死数）。
# 镜头分段：r_open 全景 → r_talk 看手机（a 到 SPEAK0）→ r_say 侧面双人（SPEAK0 到 s(R2)）→ r_back 越肩 0.8、推 0.9、看手机、PULL 起拉 0.9
#   （s(R2) 到 PULL+0.9）→ r_reply 侧面双人 1.2 秒（B 版 3.2）。
# 镜头要用餐厅的实录和语音：TAKE=takes/sample-v5-f-zh VOICE=voice/F-zh.wav（3d/tools/preview.sh 会设好）。
import math, json, os
from mathutils import Vector, Matrix, Euler
from anim import ramp, kf, blink, lerp, clamp
import tex, sets, cast

_lf = next(x['id'] for x in tex.voice()['sentences'] if x['id'].startswith('LF'))
L = [tex.line(i) for i in ('R1', _lf, 'R2')]
S = [x['s'] for x in L]                         # 开口（会话的毫秒）：0 = R1、1 = LF、2 = R2
E = [x['e'] for x in L]                         # 说完
D = [L[0]['d'], L[2]['d']]                      # 对方两句的翻译落定（这条实录的）
LFD = L[1]['d']                                 # Lin 那句的译文到（「Fish tacos…」）
A = tex.offset()                                # a：语音第 0 秒
_tl = (tex.timeline() or {}).get('restaurant') or {}
_cues = tex.voice().get('cues', {})
_ev = {e['t']: e['ms'] for e in (tex.man().get('ui') or {}).get('events', [])}
def _at(k): return _ev[k] if k in _ev else A+_cues[k]*1000
TAP_MODE, TAP_LISTEN, HOLD_DOWN, HOLD_UP = (_at(k) for k in ('tap_mode', 'tap_listen', 'hold_down', 'hold_up'))
SPEAK0 = A+_tl['speak_start']*1000 if 'speak_start' in _tl else _at('speak_start')     # 手机开始读：r_talk 让给 r_say
SPEAK1 = A+_tl['speak_end']*1000 if 'speak_end' in _tl else _at('speak_end')           # 手机读完
PULL = A+_tl['pull']*1000 if 'pull' in _tl else D[1]+600                               # 开始拉镜头

OPEN_DUR = 3.0                      # r_open：a−3.0 到 a（A 版只用后 1.6 秒，B 版全用）
OPEN_A = 1.6
TALK0 = A                           # r_talk 第 0 秒 = a（一开头就是「看手机」）
OPEN0 = TALK0-OPEN_DUR*1000
SAY0 = SPEAK0                       # r_say：手机读的那几秒，侧面双人
BACK0 = S[2]                        # r_back：s(R2) 从越肩回来
PUSH, PUSH_DUR = BACK0+800, .9      # 越肩 0.8 秒 → 推 0.9 秒到手机上
PULL_DUR = .9                       # PULL 起 0.9 秒拉回越肩，拉到头切 r_reply
REPLY0 = PULL+PULL_DUR*1000
TALK_DUR = (SAY0-TALK0)/1000
SAY_DUR = (BACK0-SAY0)/1000
BACK_DUR = (REPLY0-BACK0)/1000
REPLY_DUR = 1.2                     # A 版 1.2 秒
REPLY_DUR_B = float(os.environ.get('REPLY_B', 3.2))   # B 版放长（第五版 2.5：Lin 说「Thank you!」，再接旁白 N3；3d/tools/b.sh 按旁白的长短给 REPLY_B）
END = REPLY0+REPLY_DUR*1000
B_CUT = os.environ.get('CUT') == 'b'                   # B 版的 r_reply：Sam 写完合上本子，Lin 说「Thank you!」（voice/F-xx-b.wav 的 L2），Sam 笑着点头
_ty = next((x for x in tex.voice()['sentences'] if x['id'] == 'L2'), None)
THANKS = (A+_ty['start']*1000, A+_ty['end']*1000) if _ty else (REPLY0+500, REPLY0+1000)

LX, LY = -1.3, 3.75                 # Lin 坐在哪
SX, SY = 5.5, 1.1                  # Sam 停在哪：桌子外头那一端的外边（桌沿 x = 3.0），点菜本离桌沿留一掌宽，不压到桌面上
SAM = 8.2                           # Sam 比 Lin 大一号：站着的服务员要比坐着的客人高出一个头
LYAW = .08
# Lin 的手指点在屏幕的哪儿（屏幕的点，393×852；照 kit/phone.js 的 PHONE.TAP）：顶上「面对面」、没在听时说话条的中间、在听时说话条的中间（右边多了停止钮）
TAP = dict(f2f=(287, 78), bar=(196, 763), barLive=(164, 763))

def s_(ms): return ms/1000          # 会话毫秒 → 秒

def _rel(ms): return s_(ms-OPEN0)   # r_open 自己的秒（0～3.0）

def to_lin(w):
    """世界坐标 → Lin 自己的坐标（cast.sit 摆姿势用的那套：原点在凳面、脸朝 -Y、+X 是她的左边、1 = 小人高）"""
    v = Matrix.Rotation(-LYAW, 3, 'Z') @ (Vector(w)-Vector((LX, LY, sets.Diner.SEAT)))
    return tuple(v/sets.SQ)

def phone_at(R, px, py, lift=0.):
    """手机屏幕上一点（屏幕的点）在世界里的位置，lift = 离屏幕多高（手机自己的米）"""
    W, H = .0719-.0046, (.0719-.0046)*852/393
    return R.phone.matrix_world @ Vector(((px/393-.5)*W, (.5-py/852)*H, .0041+.0005+lift))

def looks(ms):
    """Lin 往哪儿看：1 = 看手机，0 = 看 Sam。点「面对面」前低头看手机；按完松手抬头看 Sam（手机在读）；读完低头看手机上 Sam 的回答；PULL+0.5 抬头"""
    t = s_(ms); o = _rel(ms)
    return ramp(o, 2.55, 2.9)*(1-ramp(t, s_(HOLD_UP)+.25, s_(HOLD_UP)+.6)) + ramp(t, s_(SPEAK1)+.15, s_(SPEAK1)+.5)*(1-ramp(t, s_(PULL)+.5, s_(PULL)+.85))

def lin_pose(lin, ms, blush=1, ear=1, reach=True):
    """Lin 在会话 ms 那一刻的样子。所有镜头都调它。blush、ear = 0：从背后拍（越肩）把腮红、耳钉关掉。
    r_open：低头看菜单 → Sam 打完招呼她抬头、放下菜单、笑；最后右手伸向手机（reach=False 时不伸：r_talk 看手机里只用那只「按屏幕的手」）。
    r_talk：手指点「面对面」、点一下说话条、按住、松手（press_hand 画的手，只在 r_talk 里有）；按着说 LF 时嘴 = 她那句的音量（画面里看不到她）。
    r_say：抬头看着 Sam，嘴闭着，手收回桌上。手机读完低头看手机（r_back），PULL+0.5 抬头，r_reply 里笑着点头。"""
    t = s_(ms); P = s_(PULL); o = _rel(ms)
    up = ramp(o, 2.15, 2.5)                                             # r_open：抬头、放下菜单
    ph = looks(ms)                                                       # 看手机
    breath = math.sin(t*2*math.pi/3.6)
    rch = (ramp(o, 2.55, 3.0)*(1-ramp(t, s_(HOLD_UP)+.2, s_(HOLD_UP)+.8))) if reach else 0.
    happy = ramp(t, P+.5, P+.9)                                          # 看完 Sam 的回答，抬头笑
    nod = kf(t, (P+.95, 0), (P+1.12, 1), (P+1.35, 0), (P+1.5, .7), (P+1.7, 0))
    talk = min(1, tex.vol(ms, 'lin')*1.35)
    rest = Vector((.17, -.30, .245))                                     # 手放在桌上（球心比桌面高一个手的半径）
    tip = Vector(to_lin(PHONE_PT)) if PHONE_PT else rest
    hr = rest.lerp(rest.lerp(tip, .62), rch)                             # 往手机那边伸（够不着全程：小人胳膊短，伸到六成，像在点）
    head = (lerp(lerp(.30, -.10, up), .38, ph)+.12*nod+.012*breath, 0, lerp(lerp(0, .55, up), .40, ph))
    cast.sit(lin, (LX, LY, sets.Diner.SEAT), LYAW, sets.SQ, sets.Diner.FLOOR, fy=-.28, fx=.11,
             hl=(-.17, -.30, lerp(.30, .245, up)), hr=tuple(hr) if up >= 1 else (.17, -.30, lerp(.30, .245, up)),
             bl=(-.10, .02, -.06), br=lerp((.10, .02, -.06), (.06, .02, -.02), rch),
             lean=(lerp(.10, .03, up)+.05*ph+.03*rch+.03*nod+.004*breath, 0),
             head=head, look=(lerp(lerp(0, .022, up), .004, ph), lerp(lerp(-.02, .012, up), -.02, ph)),
             blink=blink(t, 2), smile=lerp(.5, 1.1, up)+.45*happy*(1-clamp(talk*2)), blush=blush, ear=ear)
    lin.mouthK.set(talk)

PHONE_PT = None                     # 手机在世界里的中心（r_* 的 build 里 bind(R) 填上）：Lin 往那儿伸手
def bind(R):
    global PHONE_PT
    import bpy
    bpy.context.view_layer.update(); PHONE_PT = phone_at(R, 196, 600)

class PressHand:
    """Lin 按屏幕的手（第五版第 4 节「要新做的」）：特写里只露一只手和一截袖子，从画面下沿进来。
    食指（软管）+ 握着的拳头（扁球）+ 拇指 + 深青色袖子，按手机自己的「上」、法线摆：手指从屏幕下方斜着伸上来，指尖落在要点的地方。
    动作（会话的钟）：tap_mode 前 0.9 秒伸进来，点「面对面」；挪到说话条，tap_listen 点一下；缩回画面外；hold_down 前 0.6 秒再进来，
    按住（指尖落在说话条中间、压进去一点），hold_up 抬起来、缩出画面。不在画面里时藏起来（别的镜头看不到它）。"""
    def __init__(self, R, lin):
        import bpy
        from people import ball, Tube, clay
        bpy.context.view_layer.update()
        self.R = R; M = R.phone.matrix_world.to_3x3()
        self.n = (M @ Vector((0, 0, 1))).normalized(); self.up = (M @ Vector((0, 1, 0))).normalized(); self.right = self.n.cross(self.up).normalized()*-1
        sk = next(c for c in lin.hand[0].children).data.materials[0]
        sl = clay('press_sleeve', cast.C['teal'], .6, bump=.12)
        self.f = Tube('press_f', sk, .105, .118, 18, 14); self.th = Tube('press_t', sk, .11, .12, 14, 14)
        self.fist = ball('press_fist', .30, sk, (1.0, .78, .86), seg=28)
        self.sleeve = Tube('press_sl', sl, .33, .36, 12, 20); self.cuff = ball('press_cuff', .34, sl, (1, 1, .5), seg=24)
        self.parts = [self.f.o, self.th.o, self.fist, self.sleeve.o, self.cuff]
    def keys(self):
        T = TAP; tm, tl, hd, hu = s_(TAP_MODE), s_(TAP_LISTEN), s_(HOLD_DOWN), s_(HOLD_UP)
        away = 4.2
        return ((tm-.95, (*T['f2f'], away)), (tm-.2, (*T['f2f'], .22), 'out'), (tm, (*T['f2f'], 0)), (tm+.12, (*T['f2f'], 0)),
                (tm+.4, (*T['f2f'], .5)), (tl-.2, (*T['bar'], .3)), (tl, (*T['bar'], 0)), (tl+.12, (*T['bar'], 0)),
                (tl+.7, (*T['bar'], away), 'in'), (hd-.6, (*T['barLive'], away)), (hd-.05, (*T['barLive'], 0), 'out'),
                (hd+.1, (*T['barLive'], -.004)), (hu, (*T['barLive'], -.004)), (hu+.15, (*T['barLive'], .2)), (hu+.75, (*T['barLive'], away), 'in'))
    def pose(self, ms):
        t = s_(ms); px, py, lift = kf(t, *self.keys())
        hide = lift > 4.0 or t < self.keys()[0][0] or t > self.keys()[-1][0]
        for o in self.parts: o.hide_render = hide
        if hide: return
        n, up, rt = self.n, self.up, self.right
        tip = phone_at(self.R, px, py, 0)+n*(.105+lift*.8)                  # lift 是世界单位（1 = 10 厘米）；指尖球心离屏幕一个指头半径
        d = (-up*.80+n*.52+rt*.18).normalized()                              # 手指往哪边伸回去：屏幕下方、朝镜头、偏右（右手）
        k = tip+d*.95                                                        # 指根
        self.f.set(tip, tip+d*.32, tip+d*.64, k)
        c = k+d*.30-rt*.05; self.fist.location = c
        self.fist.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        tb = c-rt*.26+up*.05+n*.08; self.th.set(tb, tb+(tip-tb)*.15-rt*.02, tb+(tip-tb)*.28+n*.04, tb+(tip-tb)*.38+n*.05)
        w = c+d*.32; self.cuff.location = w; self.cuff.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        self.sleeve.set(w, w+d*.9, w+d*1.8, w+d*2.8)

def menu_pose(R, ms):
    """菜单：r_open 里 Lin 拿着、立起来看（对折 14 度），抬头时放到桌上、摊开（外沿翘起一点点），之后一直平放着"""
    up = ramp(_rel(ms), 2.15, 2.5); m = sets.Diner.MENU_DOWN; menu = R.menu
    menu.location = (m[0], m[1], m[2]+lerp(.89, 0, up)); menu.rotation_euler = (lerp(math.radians(62), math.radians(1), up), 0, .08)
    for h in R.mhalves: h.rotation_euler = (0, h['side']*math.radians(lerp(14, -2, up)), 0)

def sam_pose(sam, ms):
    """Sam 在会话 ms 那一刻的样子：
    r_open：从画面右边滑进来（0.4～1.9，身子轻轻一颠一颠，不迈步），停在桌边，举手打招呼（1.85 起），笑。
    R1：嘴 = 音量，本子往下点一下。手机读的时候（SPEAK0～SPEAK1）身子往手机那边倾、头歪过去侧耳听，嘴闭着；读完点头两下。
    R2：嘴 = 音量，张开的那只手往外摊一下（「没问题」）。r_reply：低头在本子上写。"""
    t = s_(ms); o = _rel(ms); s1, s3, e3 = s_(S[0]), s_(S[2]), s_(E[2]); k0, k1 = s_(SPEAK0), s_(SPEAK1)
    walk = 1-ramp(o, 1.6, 1.95); k = ramp(o, .4, 1.9, 'out'); x = lerp(10.5, SX, k); y = lerp(1.9, SY, k)
    bob = .018*abs(math.sin(o*2*math.pi*1.6))*walk                                      # 滑进来，身子一颠一颠（脚不迈步：小人腿短，迈步像踢腿）
    drop = ramp(o, 2.5, 2.8)                                                            # 打完招呼，手先从外侧放下来（不从脸前面划过去）
    hold = ramp(t, s_(TALK0)-.25, s_(TALK0)+.25)                                        # 再收到腰前扶着本子
    wave = ramp(o, 1.85, 2.15)*(1-drop); wv = math.sin((o-1.9)*9)*.05*wave
    dip = kf(t, (s1+.05, 0), (s1+.18, 1), (s1+.36, 0))                                  # 本子往下点一下
    listen = ramp(t, k0+.1, k0+.6)*(1-ramp(t, k1+.1, k1+.6))                             # 侧耳听手机
    nod = kf(t, (k1+.05, 0), (k1+.22, 1), (k1+.42, 0), (k1+.58, .8), (k1+.78, 0)) + kf(t, (e3+.3, 0), (e3+.45, .6), (e3+.65, 0))
    ok = kf(t, (s3+.15, 0), (s3+.45, 1), (e3-.2, 1), (e3+.3, 0))                        # 「没问题」：张开的那只手往外摊
    write = ramp(t, e3+.5, e3+.8)
    th0, th1 = s_(THANKS[0]), s_(THANKS[1])
    if B_CUT:                                                                           # B 版：Lin 道谢前 Sam 写完，本子收回腰前；道谢后笑着点一下头
        write *= 1-ramp(t, th0-.55, th0-.2)
        nod += kf(t, (th1+.05, 0), (th1+.25, .9), (th1+.5, 0))
    scrib = math.sin(t*2*math.pi*3.2)*.014*write
    hl = Vector((-.06, -.15, .29-.025*dip-.03*write))                                    # 拿本子的手在腰上，低过桌面
    walkp, wavep, holdp = Vector((.22, -.05, .20)), Vector((.345+wv, -.12, .64)), Vector((.05+scrib, -.16, .31-.025*write))
    hr = walkp.lerp(wavep, ramp(o, 1.85, 2.15)).lerp(Vector((.30, -.06, .24)), drop).lerp(holdp, hold).lerp(Vector((.16, -.17, .40)), ok)
    q0 = (hr-Vector((.124, 0, .395))).to_track_quat('Z', 'Y'); hrr = q0.slerp(Euler((-.9, 0, -.3)).to_quaternion(), hold*(1-ok*.6)).to_euler()
    face = ramp(t, s_(TALK0)-.5, s_(TALK0)+.3)                                          # 打完招呼转过来正对着 Lin
    front = ramp(t, k0-.3, k0+.2)                                                       # 侧面双人（r_say 起）：身子往外转一点，看得到她的脸和本子
    sam.pose(pos=(x, y, sets.Diner.FLOOR), yaw=-math.pi/2+.22-.60*face+.45*front, size=SAM,
             hop=bob, fl=(-.085, -.02, .045), fr=(.085, -.02, .045), kl=(0, -.05, 0), kr=(0, -.05, 0),
             hl=tuple(hl), hlr=(-1.15+.25*write, 0, .25), bl=(-.06, -.04, -.08),
             hr=tuple(hr), hrr=tuple(hrr), br=lerp((.10, .02, -.06), (.15, .03, -.12), wave),
             lean=(.14*listen, -.05*listen),
             head=(.08+.14*nod+.20*write+.10*listen, -.10*wave-.22*listen, -.10-.12*listen), look=(-.012, -.004-.014*write-.01*listen),
             blink=blink(t, 7), smile=1.0 if tex.vol(ms, 'sam') else 1.35-.35*listen)
    sam.mouthK.set(min(1, tex.vol(ms, 'sam')*1.35))

CUES = dict(a=A, open0=OPEN0, talk0=TALK0, say0=SAY0, back0=BACK0, push=PUSH, pull=PULL, reply0=REPLY0, end=END,
            s=S, e=E, d=D, lfd=LFD, tap_mode=TAP_MODE, tap_listen=TAP_LISTEN, hold_down=HOLD_DOWN, hold_up=HOLD_UP,
            speak0=SPEAK0, speak1=SPEAK1, p1=tex.phone_line())     # 给 3d/tools/cut.py 排画面上的字（run.py --cues 打出来）
