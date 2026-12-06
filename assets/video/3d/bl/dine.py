# 餐厅这一段（第四版 A4～A6：r_open → r_talk → r_reply）共用的钟和 Lin、Sam 的动作，照 bl/meet.py 的写法。
# 三个镜头背靠背接起来，片子的钟和会话的钟一比一往前走：Lin、Sam 的姿势、菜单、手机屏幕都只按「会话的毫秒」算，切镜头时人不跳。
# 时刻（第四版 4.2、第 5 节）：a = 语音 voice/R.wav 第 0 秒；s、e = R1 R2 L2 的开口、说完（语音的 json，所有语言一样）；
# PULL = 开始拉镜头，从 3d/timeline.json 的 restaurant 来（主版实录定的死数）；没有就按这条实录算 d2+0.6。
# 镜头要用餐厅的实录和语音：TAKE=takes/sample-v4-r-en-zh（或真机那条） VOICE=voice/R.wav（3d/tools/preview.sh restaurant 会设好）。
import math
from mathutils import Vector, Matrix, Euler
from anim import ramp, kf, blink, lerp, clamp
import tex, sets, cast

L = [tex.line(i) for i in ('R1', 'R2', 'L2')]
S = [x['s'] for x in L]                         # 开口（会话的毫秒）
E = [x['e'] for x in L]                         # 说完
D = [x['d'] for x in L[:2]]                     # 翻译落定（这条实录的）
A = tex.offset()                                # a：语音第 0 秒
_tl = (tex.timeline() or {}).get('restaurant')
PULL = A+_tl['pull']*1000 if _tl else D[1]+600  # 开始拉镜头
S3, E3 = S[2], E[2]                             # Lin 说 L2

OPEN_DUR = 3.0                      # r_open：a−3.0 到 a（A 版只用后 2.0 秒，B 版全用）
OPEN_A = 2.0
TALK0 = A                           # r_talk 第 0 秒 = a
OPEN0 = TALK0-OPEN_DUR*1000
PUSH, PUSH_DUR = S[0]+1000, .9      # s1+1.0 起 0.9 秒推到手机上（「越肩」1.5 秒）
PULL_DUR = .9                       # PULL 起 0.9 秒拉回「越肩」
REPLY0 = PULL+1100                  # r_reply 第 0 秒：拉回 0.9 秒，停 0.2 秒再切（同开会的拉回；第二版小样：拉到头就切，看不清 Lin 抬头）
TALK_DUR = (REPLY0-TALK0)/1000
REPLY_DUR = (E3+600-REPLY0)/1000    # A 版：到 L2 说完后 0.6 秒
REPLY_DUR_B = (E3+2600-REPLY0)/1000 # B 版：到 e3+2.6（Sam 合上本子，转身）
END = REPLY0+REPLY_DUR*1000

LX, LY = -1.3, 3.75                 # Lin 坐在哪
SX, SY = 5.5, 1.1                  # Sam 停在哪：桌子外头那一端的外边（桌沿 x = 3.0），点菜本离桌沿留一掌宽，不压到桌面上
SAM = 8.2                           # Sam 比 Lin 大一号：站着的服务员要比坐着的客人高出一个头
LYAW = .08

def s_(ms): return ms/1000          # 会话毫秒 → 秒

def _rel(ms): return s_(ms-OPEN0)   # r_open 自己的秒（0～3.0）

def risotto():
    """菜单上「蘑菇烩饭」那一行（右半页第二行，芥末黄的色块）的世界坐标：Lin 的手指点在这儿"""
    m = sets.Diner.MENU_DOWN; a = .08; lx, ly = .88, .85-.38
    return Vector((m[0]+lx*math.cos(a)-ly*math.sin(a), m[1]+lx*math.sin(a)+ly*math.cos(a), m[2]+.06))

def to_lin(w):
    """世界坐标 → Lin 自己的坐标（cast.sit 摆姿势用的那套：原点在凳面、脸朝 -Y、+X 是她的左边、1 = 小人高）"""
    v = Matrix.Rotation(-LYAW, 3, 'Z') @ (Vector(w)-Vector((LX, LY, sets.Diner.SEAT)))
    return tuple(v/sets.SQ)

def lin_pose(lin, ms, blush=1, ear=1):
    """Lin 在会话 ms 那一刻的样子。三个镜头都调它。blush、ear = 0：从背后拍（越肩）把腮红、耳钉关掉。
    r_open：低头看菜单 → Sam 打完招呼她抬头、放下菜单、笑。
    r_talk：s1+0.5 低头看手机（越肩里看得到她的头低下去）；特写期间只呼吸、眨眼；PULL+0.5 抬头看 Sam。
    r_reply：0.0 看着 Sam，左手（靠 Sam 那只）伸向菜单；s3 手指点在烩饭的色块上，嘴 = L2 的音量；说到「With salad」抬头笑一下。"""
    t = s_(ms); P = s_(PULL); s1 = s_(S[0]); s3, e3 = s_(S3), s_(E3); o = _rel(ms)
    up = ramp(o, 2.15, 2.5)                                             # r_open：抬头、放下菜单
    down = ramp(t, s1+.5, s1+.9)*(1-ramp(t, P+.5, P+.85))                 # 看手机
    breath = math.sin(t*2*math.pi/3.6)
    reach = kf(t, (s_(REPLY0)+.05, 0), (s3-.05, 1), (e3+.4, 1), (e3+1.0, 0))       # 左手伸到菜单上
    tap = kf(t, (s3-.05, 0), (s3+.08, 1), (s3+.22, 0), (s3+.30, .6), (s3+.42, 0))  # 手指点两下
    w = s3+(e3-s3)*.60                                                   # 「With salad」大约从这儿开始
    lift = kf(t, (w-.1, 0), (w+.15, 1), (e3+.5, 1), (e3+1.0, .3))
    talk = min(1, tex.vol(ms, 'lin')*1.35)
    rp = Vector(to_lin(risotto()))+Vector((0, .01, .052))                # 手（球）落在色块上面一点
    rest = Vector((.17, -.30, .245))                                     # 手放在桌上（球心比桌面高一个手的半径）
    hr = rest.lerp(rp+Vector((0, 0, .012*(1-tap))), reach)
    look_phone = down
    head = (lerp(lerp(.30, -.10, up), .38, look_phone)+.10*reach*(1-lift)-.08*lift+.012*breath,
            0, lerp(lerp(0, .55, up), .40, look_phone)-.15*reach*(1-lift))
    cast.sit(lin, (LX, LY, sets.Diner.SEAT), LYAW, sets.SQ, sets.Diner.FLOOR, fy=-.28, fx=.11,
             hl=(-.17, -.30, lerp(.30, .245, up)), hr=tuple(hr) if up >= 1 else (.17, -.30, lerp(.30, .245, up)),
             bl=(-.10, .02, -.06), br=lerp((.10, .02, -.06), (.06, .02, -.02), reach),
             lean=(lerp(.10, .03, up)+.05*down+.06*reach*(1-lift)+.004*breath, 0),
             head=head, look=(lerp(lerp(0, .022, up), .004, look_phone), lerp(lerp(-.02, .012, up), -.02, look_phone)),
             blink=blink(t, 2), smile=lerp(.5, 1.1, up)+.35*lift*(1-clamp(talk*2)), blush=blush, ear=ear)
    lin.mouthK.set(talk)

def menu_pose(R, ms):
    """菜单：r_open 里 Lin 拿着、立起来看（对折 14 度），抬头时放到桌上、摊开（外沿翘起一点点），之后一直平放着"""
    up = ramp(_rel(ms), 2.15, 2.5); m = sets.Diner.MENU_DOWN; menu = R.menu
    menu.location = (m[0], m[1], m[2]+lerp(.89, 0, up)); menu.rotation_euler = (lerp(math.radians(62), math.radians(1), up), 0, .08)
    for h in R.mhalves: h.rotation_euler = (0, h['side']*math.radians(lerp(14, -2, up)), 0)

def sam_pose(sam, ms):
    """Sam 在会话 ms 那一刻的样子：
    r_open：从画面右边滑进来（0.4～1.9，身子轻轻一颠一颠，不迈步），停在桌边，举手打招呼（1.85 起），笑。
    r_talk：a−0.2 起手放下来，两只手在腰前拿着本子（低过桌面）；s1 开口，嘴 = 音量，本子往下点一下；s2 两只手左右各轻轻摊一下（汤、沙拉；幅度小，贴着身子，不伸进「看手机」的画面）。
    r_reply：（PULL+0.85 起身子往外转一点）看着 Lin；e3+0.2 点头，低头在本子上写（张开的那只手在本子上来回动）；B 版 e3+1.4 合上本子，转身。"""
    t = s_(ms); o = _rel(ms); s1, s2 = s_(S[0]), s_(S[1]); e3 = s_(E3)
    walk = 1-ramp(o, 1.6, 1.95); k = ramp(o, .4, 1.9, 'out'); x = lerp(10.5, SX, k); y = lerp(1.9, SY, k)
    bob = .018*abs(math.sin(o*2*math.pi*1.6))*walk                                      # 滑进来，身子一颠一颠（脚不迈步：小人腿短，迈步像踢腿）
    drop = ramp(o, 2.5, 2.8)                                                            # 打完招呼，手先从外侧放下来（不从脸前面划过去）
    hold = ramp(t, s_(TALK0)-.25, s_(TALK0)+.25)                                        # 再收到腰前扶着本子
    wave = ramp(o, 1.85, 2.15)*(1-drop); wv = math.sin((o-1.9)*9)*.05*wave
    dip = kf(t, (s1+.05, 0), (s1+.18, 1), (s1+.36, 0))                                  # 本子往下点一下（笔点本子）
    soup = kf(t, (s2+.30, 0), (s2+.55, 1), (s2+.90, 0))                                 # 「soup」：张开的那只手往外摊
    salad = kf(t, (s2+.85, 0), (s2+1.10, 1), (s2+1.45, 0))                              # 「salad」：拿本子的那只手往外摊
    nod = kf(t, (e3+.2, 0), (e3+.38, 1), (e3+.6, 0), (e3+.78, .7), (e3+1.0, 0))
    write = ramp(t, e3+.45, e3+.75)*(1-ramp(t, e3+1.4, e3+1.7))
    scrib = math.sin(t*2*math.pi*3.2)*.014*write
    turn = ramp(t, e3+1.6, e3+2.4)                                                       # B 版：转身
    # 右手（hand[0]，拿本子）在胸前；左手（hand[1]，张开的）：走路时垂着 → 举到脸旁边打招呼 → 放下来扶着本子 → 摊手 → 写字
    hl = Vector((-.06, -.15, .29-.025*dip-.03*write)).lerp(Vector((-.10, -.12, .35)), salad)      # 拿本子的手在腰上，低过桌面、不伸到桌子上方
    walkp, wavep, holdp = Vector((.22, -.05, .20)), Vector((.345+wv, -.12, .64)), Vector((.05+scrib, -.16, .31-.025*write))
    hr = walkp.lerp(wavep, ramp(o, 1.85, 2.15)).lerp(Vector((.30, -.06, .24)), drop).lerp(holdp, hold).lerp(Vector((.10, -.12, .37)), soup)
    # 张开的手怎么转：走路、打招呼时顺着胳膊（people.Person.pose 的默认算法，肩在 (.124, 0, .395)），扶本子时手心朝下，中间慢慢转过去（不跳）
    q0 = (hr-Vector((.124, 0, .395))).to_track_quat('Z', 'Y'); hrr = q0.slerp(Euler((-.9, 0, -.3)).to_quaternion(), hold).to_euler()
    face = ramp(t, s_(TALK0)-.5, s_(TALK0)+.3)                                          # 打完招呼转过来正对着 Lin（越肩里看得到她的脸）
    front = ramp(t, s_(PULL)+.85, s_(PULL)+1.4)                                          # 切到侧面双人前后：身子往外（-Y）转一点，准备记单（侧面双人里看得到她的脸和本子）
    sam.pose(pos=(x, y, sets.Diner.FLOOR), yaw=-math.pi/2+.22-.60*face+.60*front+turn*2.4, size=SAM,
             hop=bob, fl=(-.085, -.02, .045), fr=(.085, -.02, .045), kl=(0, -.05, 0), kr=(0, -.05, 0),
             hl=tuple(hl), hlr=(-1.15+.25*write, 0, .25), bl=(-.06, -.04, -.08),
             hr=tuple(hr), hrr=tuple(hrr), br=lerp((.10, .02, -.06), (.15, .03, -.12), wave),
             head=(.08+.14*nod+.20*write, -.10*wave, -.10), look=(-.012, -.004-.014*write),
             blink=blink(t, 7), smile=1.35 if not tex.vol(ms, 'sam') else 1.0)
    sam.mouthK.set(min(1, tex.vol(ms, 'sam')*1.35))

CUES = dict(a=A, open0=OPEN0, talk0=TALK0, push=PUSH, pull=PULL, reply0=REPLY0, end=END,
            s=S, e=E, d=D, l2=L[2]['text'])     # 给 3d/tools/cut.py 排画面上的字（run.py --cues 打出来）
