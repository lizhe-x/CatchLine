# 开会这一段（A1～A5：m_open → m_talk → m_turn）共用的钟和 Lin 的动作。
# 三个镜头背靠背接起来，片子的钟和会话的钟一比一往前走，所以 Lin 的姿势、屏幕、同事的嘴都只按「会话的毫秒」算：切镜头时人不跳。
# 时刻全从这条实录的 manifest.json 来（tex.lines）：s = 开口、e = 说完、d = 翻译落定（剧本第三版 5.3）。换一条实录重渲就对上。
import math
from anim import ramp, kf, blink, lerp, clamp
import tex, sets

s1, s2, s3 = tex.lines('M1', 'M2', 'M3')
S = [s['speech_start_ms'] for s in (s1, s2, s3)]
E = [s['speech_end_ms'] for s in (s1, s2, s3)]
D = [s['target_done_ms'] for s in (s1, s2, s3)]

TALK0 = S[0]-600                    # m_talk 第 0 秒 = M1 开口前 0.6 秒
OPEN_DUR = 2.5                      # m_open（A1）
OPEN0 = TALK0-OPEN_DUR*1000
PUSH = E[0]+800                     # 剧本：e1+0.8 起 1.2 秒推到手机特写
PUSH2 = E[1]+800                    # e2+0.8 起再推近 10%
TURN0 = D[2]+1000                   # m_turn 第 0 秒 = M3 翻译落定后 1 秒（m_talk 到这儿结束）
TALK_DUR = (TURN0-TALK0)/1000
TURN_DUR = 3.0                      # m_turn（A5）
END = TURN0+TURN_DUR*1000

def s_(ms): return ms/1000          # 会话毫秒 → 秒（ramp、kf 用秒）

def lin_pose(lin, ms):
    """Lin 在会话 ms 那一刻的样子。三个镜头都调它。
    m_open：看屏幕，手在键盘边，呼吸、眨眼；s1+0.4 头往下、往右转向手机（15 度左右）；d1、d2、d3 轻点头；d3 眉毛一抬（眼睛往上一点、笑开一点）；
    m_turn：+0.5 眼睛回到屏幕正中，+1.0 点头，+1.3 开口回答（嘴按固定的小曲线动，没有声音），右手抬起比划一下。"""
    t = s_(ms); u = s_(ms-TURN0)
    look = ramp(t, s_(S[0]+400), s_(S[0]+900))*(1-ramp(u, .5, .85))
    nod = sum(kf(t, (s_(d), 0), (s_(d)+.18, 1), (s_(d)+.45, 0)) for d in D)+kf(u, (1.0, 0), (1.18, 1), (1.45, 0))
    brow = ramp(t, s_(D[2]), s_(D[2])+.25)*(1-ramp(u, 1.6, 2.4))
    breath = math.sin(t*2*math.pi/3.6)
    talk = (.32+.32*math.sin((u-1.3)*13)*math.sin((u-1.3)*3.1))*ramp(u, 1.3, 1.4)*(1-ramp(u, 2.7, 2.8)) if 1.3 <= u < 2.8 else 0
    gest = kf(u, (1.4, 0), (1.8, 1), (2.4, 1), (2.85, 0))
    hr = lerp((.125, -.30, .09), (.20, -.32, .24), gest)
    lin.pose(pos=(0, 0, sets.Desk.SEAT), yaw=math.pi, size=sets.SQ, hip=.145, squash=1+.012*breath,
             hl=(-.125, -.30, .09), hr=hr, bl=(-.10, .02, -.06), br=lerp((.10, .02, -.06), (.12, .04, -.10), gest),
             fl=(-.10, -.38, -.12), fr=(.10, -.38, -.12), kl=(0, -.14, .10), kr=(0, -.14, .10), lean=(.05+.006*breath, 0),
             head=(.05+.10*look+.06*nod-.012*breath, 0, -.15*look), look=(-.022*look, -.006-.014*look+.006*brow),
             blink=max(blink(t, 2), kf(s_(ms-OPEN0), (1.45, 0), (1.53, 1), (1.62, 0))), smile=.55+.25*brow+.15*clamp(talk*3))
    lin.mouthK.set(talk)

def priya_motion(ms):
    """同事在会议窗口里（call_bust）：A1 里听别人说话时点头（OPEN0+0.8）；s3 身子往前倾（在问人），问完慢慢靠回去"""
    t = s_(ms)
    nod = kf(s_(ms-OPEN0), (.8, 0), (1.0, 1), (1.3, 0), (1.5, .6), (1.75, 0))
    lean = ramp(t, s_(S[2])-.1, s_(S[2])+.4)*(1-ramp(t, s_(E[2])+.6, s_(E[2])+1.6))
    return nod, lean
