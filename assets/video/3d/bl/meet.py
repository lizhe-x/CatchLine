# 开会这一段（第五版 A1～A3：m_open → m_talk → m_turn，B 版再接 m_back；第五版去掉了 M1，只剩 M2 M3 L1）共用的钟和 Lin、Priya 的动作。
# 几个镜头背靠背接起来，片子的钟和会话的钟一比一往前走，所以 Lin 的姿势、屏幕、同事的嘴都只按「会话的毫秒」算：切镜头时人不跳。
# 时刻（第五版 2.2）：a = 语音 voice/M.wav 第 0 秒；s、e = 每句开口、说完（语音的 json，所有语言一样）；下标 0 = M2、1 = M3、2 = L1。
# PUSH = s(M2)+1.0；PULL = 开始拉镜头，从 3d/timeline.json 来（主版实录定的死数，语音的钟上的秒）；没有就按这条实录算 d(M3)+0.6。
import math
from anim import ramp, kf, blink, lerp, clamp
import tex, sets

L = [tex.line(i) for i in ('M2', 'M3', 'L1')]
S = [x['s'] for x in L]                         # 开口（会话的毫秒）
E = [x['e'] for x in L]                         # 说完
D = [x['d'] for x in L[:2]]                     # 翻译落定（这条实录的）：d(M2)、d(M3)
A = tex.offset()                                # a：语音第 0 秒
_tl = (tex.timeline() or {}).get('meeting')
PULL = A+_tl['pull']*1000 if _tl else D[1]+600  # 开始拉镜头
S4, E4 = S[2], E[2]                             # Lin 说 L1

OPEN_DUR = 4.0                      # m_open：a−4.0 到 a（A 版只用后 2.0 秒，B 版全用）
OPEN_A = 1.6                        # 第五版 A1 只有 1.6 秒
TALK0 = A                           # m_talk 第 0 秒 = a
OPEN0 = TALK0-OPEN_DUR*1000
PUSH, PUSH_DUR = S[0]+1000, 1.0     # s(M2)+1.0 起 1.0 秒推到手机上（「看屏幕」1.5 秒）
PULL_DUR = .9                       # PULL 起 0.9 秒拉回
TURN0 = PULL+1100                   # m_turn 第 0 秒（「拉回」停 0.2 秒）
TALK_DUR = (TURN0-TALK0)/1000
TURN_DUR = (E4+600-TURN0)/1000      # m_turn 到 L1 说完后 0.6 秒
BACK0, BACK_DUR = E4+600, 2.0       # m_back（B4，还没做）
END = TURN0+TURN_DUR*1000

def s_(ms): return ms/1000          # 会话毫秒 → 秒（ramp、kf 用秒）

def lin_pose(lin, ms, blush=1, ear=1):
    """Lin 在会话 ms 那一刻的样子。三个镜头都调它。blush=0：从背后拍的镜头把腮红关掉（第四版第 8 节第 3 条）；ear=0：耳钉也藏起来（离镜头近时像一颗大球）。
    s1+0.4 头往下、往右转向手机；手机特写期间只呼吸、眨眼（看不到她，不安排要紧的动作）；
    PULL+0.5 点头（幅度是第三版的两倍，肩膀跟着往前一点，从背后也看得出）；PULL+0.8 起头转回屏幕，m_turn 第 0 秒已经看着 Priya；
    s4−0.3 吸一口气、身子直一点；s4～e4 说 L1：嘴 = 她那句的音量，「Yes」时轻点头，右手抬起比划一下；e4+0.2 笑，肩膀松下来。"""
    t = s_(ms); P = s_(PULL); s4, e4 = s_(S4), s_(E4)
    look = ramp(t, s_(S[0]+400), s_(S[0]+900))*(1-ramp(t, P+.8, P+1.1))
    nod = kf(t, (P+.5, 0), (P+.68, 1), (P+.95, 0))
    yes = kf(t, (s4+.05, 0), (s4+.22, 1), (s4+.45, 0))
    breath = math.sin(t*2*math.pi/3.6)
    up = kf(t, (s4-.3, 0), (s4, 1), (e4+.2, 1), (e4+.7, 0))          # 吸气、坐直
    relax = ramp(t, e4+.2, e4+.6)                                      # 说完，肩膀松下来
    talk = min(1, tex.vol(ms, 'lin')*1.35)
    gest = kf(t, (s4+.15, 0), (s4+.55, 1), (e4-.25, 1), (e4+.25, 0))
    hr = lerp((.125, -.30, .09), (.20, -.32, .24), gest)
    lin.pose(pos=(0, 0, sets.Desk.SEAT), yaw=math.pi, size=sets.SQ, hip=.145, squash=1+.012*breath+.018*up-.015*relax,
             hl=(-.125, -.30, .09), hr=hr, bl=(-.10, .02, -.06), br=lerp((.10, .02, -.06), (.12, .04, -.10), gest),
             fl=(-.10, -.38, -.12), fr=(.10, -.38, -.12), kl=(0, -.14, .10), kr=(0, -.14, .10),
             lean=(.05+.006*breath+.045*nod-.025*up+.012*relax, 0),
             head=(.05+.10*look+.12*nod+.05*yes-.012*breath-.02*up, 0, -.15*look), look=(-.022*look, -.006-.014*look),
             blink=blink(t, 2), smile=.55+.3*relax+.1*clamp(talk*3), blush=blush, ear=ear)
    lin.mouthK.set(talk)

def priya_motion(ms):
    """同事在会议窗口里（call_bust）。返回 nod、lean、tilt、happy：
    a−1.2 听别人说话时点头；s3 身子往前倾（在问人）；e3 起看着镜头等回答，头微微歪一点；e4+0.2 笑、点头两下，慢慢靠回去"""
    t = s_(ms); e4 = s_(E4)
    nod = kf(s_(ms-A), (-1.4, 0), (-1.2, 1), (-.9, 0), (-.7, .6), (-.45, 0)) + kf(t, (e4+.2, 0), (e4+.4, 1), (e4+.65, 0), (e4+.85, .8), (e4+1.1, 0))
    lean = ramp(t, s_(S[1])-.1, s_(S[1])+.4)*(1-ramp(t, e4+.4, e4+1.6))         # M3 问人
    tilt = ramp(t, s_(E[1]), s_(E[1])+.6)*(1-ramp(t, s_(S4), s_(S4)+.5))
    happy = ramp(t, e4+.2, e4+.5)
    return nod, lean, tilt, happy

CUES = dict(a=A, open0=OPEN0, talk0=TALK0, push=PUSH, pull=PULL, turn0=TURN0, end=END,
            s=S, e=E, d=D, l1=L[2]['text'])     # 给 3d/tools/cut.py 排画面上的字（run.py --cues 打出来）
