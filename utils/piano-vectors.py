import sys
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
from fontTools.svgLib.path import parse_path

# All geometry is in a 3200 x 2136 viewBox. The renderer scales the outlines
# at the actual display resolution, and a host build supplies Mu's RAW BMP.
font = TTFont(sys.argv[1])
lookup = font.getBestCmap()
parts = []
class Outline(BasePen):
    def __init__(self, glyphs=None):
        super().__init__(glyphs)
        self.lines=[]
    def _moveTo(self,p): self.start=self.last=p
    def _lineTo(self,p):
        self.lines.append((*self.last,*p))
        self.last=p
    def _closePath(self): self._lineTo(self.start)
    def _endPath(self): self._closePath()
    def _qCurveToOne(self,p1,p2):
        p0=self.last
        n=max(2,min(24,int((max(abs(a-2*b+c) for a,b,c in zip(p0,p1,p2))/2)**0.5)+1))
        for i in range(1,n+1):
            t=i/n
            self._lineTo(tuple((1-t)**2*a+2*(1-t)*t*b+t*t*c for a,b,c in zip(p0,p1,p2)))
    def _curveToOne(self,p1,p2,p3):
        p0=self.last
        for i in range(1,17):
            t=i/16
            self._lineTo(tuple((1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d for a,b,c,d in zip(p0,p1,p2,p3)))

def store(name, lines):
    edges=[]
    for path in lines:
        x1,y1,x2,y2=[round(coord*16) for coord in path]
        if y1==y2: continue
        edges.append((x1,y1,x2,y2,1) if y1<y2 else (x2,y2,x1,y1,-1))
    edges.sort(key=lambda e:e[1])
    left=min(min(e[0],e[2]) for e in edges)
    right=max(max(e[0],e[2]) for e in edges)
    parts.append((name,edges,left,right))

def shape(name,d):
    pen=Outline()
    parse_path(d,pen)
    store(name,pen.lines)

def text(name,label,weight,x,y,w,h):
    glyphs=font.getGlyphSet(location={'wght':weight})
    lines=[]
    advance=0
    for index,char in enumerate(label):
        pen=Outline(glyphs)
        g=glyphs[lookup[ord(char)]]
        g.draw(pen)
        if name=='credits' and index==len(label)-2:
            assert label[index:]=='OS'
            bounds=[coord+advance for edge in pen.lines for coord in edge[::2]]
            o_center=(min(bounds)+max(bounds))/2
        lines.extend((a+advance,-b,c+advance,-d) for a,b,c,d in pen.lines)
        advance+=g.width
    xs=[v for line in lines for v in line[::2]]
    ys=[v for line in lines for v in line[1::2]]
    left,top=min(xs),min(ys)
    sx,sy=w/(max(xs)-left),h/(max(ys)-top)
    store(name,[(x+(a-left)*sx,y+(b-top)*sy,x+(c-left)*sx,y+(d-top)*sy) for a,b,c,d in lines])
    if name=='credits':
        center=int(x+(o_center-left)*sx)+0.5
        shape('accent',f'M{center-14.5} 1794 H{center+14.5} V1798 H{center-14.5} Z')
        print('O center',center)

shape('wing','M240 1063 H512 L715 709 V729 L521 1068 L715 1407 V1427 L512 1073 H240 Z')
shape('wordmark','''M1127 1030 H1145 Q1148 1030 1149 1032 L1164 1054 L1180 1032 Q1181 1030 1184 1030 H1201 L1176 1065 L1202 1102 H1183 Q1181 1102 1179 1100 L1164 1078 L1148 1100 Q1147 1102 1144 1102 H1127 L1153 1065 Z
M1219 1030 H1231 Q1234 1030 1234 1033 V1099 Q1234 1102 1231 1102 H1219 Q1216 1102 1216 1099 V1033 Q1216 1030 1219 1030 Z
M1255 1046 V1035 Q1255 1032 1258 1031 Q1269 1027 1284 1027 C1308 1027 1317 1036 1317 1057 V1076 Q1317 1102 1287 1102 H1275 Q1248 1102 1248 1079 Q1248 1055 1278 1055 H1299 Q1299 1042 1282 1042 Q1268 1042 1258 1048 Q1255 1049 1255 1046 Z
M1299 1069 H1278 Q1265 1069 1265 1078 Q1265 1088 1279 1088 H1285 Q1299 1088 1299 1076 Z
M1365 1028 C1392 1028 1401 1039 1401 1065 C1401 1091 1392 1102 1365 1102 C1338 1102 1329 1091 1329 1065 C1329 1039 1338 1028 1365 1028 Z
M1365 1044 C1350 1044 1346 1049 1346 1065 C1346 1082 1350 1087 1365 1087 C1380 1087 1384 1082 1384 1065 C1384 1049 1380 1044 1365 1044 Z
M1415 1099 V1054 Q1415 1028 1444 1028 Q1458 1028 1465 1034 Q1473 1028 1487 1028 Q1516 1028 1516 1054 V1099 Q1516 1102 1513 1102 H1502 Q1499 1102 1499 1099 V1056 Q1499 1044 1487 1044 Q1474 1044 1474 1056 V1099 Q1474 1102 1471 1102 H1460 Q1457 1102 1457 1099 V1056 Q1457 1044 1444 1044 Q1432 1044 1432 1056 V1099 Q1432 1102 1429 1102 H1418 Q1415 1102 1415 1099 Z
M1537 1030 H1549 Q1552 1030 1552 1033 V1099 Q1552 1102 1549 1102 H1537 Q1534 1102 1534 1099 V1033 Q1534 1030 1537 1030 Z''')
shape('badge','M1662 1068 L1691 1019 H2054 L2083 1068 L2054 1117 H1691 Z')
shape('hatch','M1671 1068 L1695 1026 H2050 L2074 1068 L2050 1110 H1695 Z M1733 1037 H2016 V1098 H1733 Z')
text('model','Pad 8 Pro',505,1744,1042,266,50)
text('prefix','正在加载',700,1285,1599,142,35)
text('credits','Powered by AuxiliaryOS',400,1359,1756,482,44)
shape('outline','M1167 1670.5 L1177 1653 H2023 L2033 1670.5 L2023 1688 H1177 Z M1170.5 1670.5 L1179 1656 H2021 L2029.5 1670.5 L2021 1685 H1179 Z')
stages=[
    ('VERIFY','校验镜像',1), ('UNPACK','解压内核',3),
    ('DT','准备设备树',5), ('HANDOFF','启动内核',7),
    ('EARLY','初始化显示',10), ('CPU','初始化处理器',15),
    ('ROOT','挂载文件系统',25), ('SERVICES','启动核心服务',36),
    ('FIRMWARE','读取固件',46), ('DEVICES','检测设备',58),
    ('STORAGE','识别存储设备',70), ('DRIVERS','加载设备驱动',82),
    ('SESSION','启动图形界面',91), ('MENU','准备启动菜单',96),
    ('READY','启动菜单已就绪',100)
]
for key,label,pct in stages:
    text('status_'+key,'·  '+label,450,1455,1602,38+31*len(label),30)
# Center the combined visible outline, including the two tips of the badge.
brand={'wordmark','badge','hatch','model'}
min_x=min(left for name,_,left,_ in parts if name in brand)
max_x=max(right for name,_,_,right in parts if name in brand)
offset=1600*16-(min_x+max_x)//2
for index,(name,edges,left,right) in enumerate(parts):
    if name in brand:
        shifted=[(x1+offset,y1,x2+offset,y2,d) for x1,y1,x2,y2,d in edges]
        parts[index]=(name,shifted,left+offset,right+offset)
with open(sys.argv[2],'w') as out:
    def emit(line):print(line,file=out)
    emit('/* Generated vector contours. Noto Sans SC, see user/gui/fonts/OFL-NotoSansSC.txt. */')
    for name,edges,left,right in parts:
        emit('static const piano_edge edges_'+name+'[]={')
        for i in range(0,len(edges),5): emit('\t'+''.join('{%d,%d,%d,%d,%d},'%v for v in edges[i:i+5]))
        emit('};')
        emit(f'static const piano_path path_{name}={{edges_{name},{len(edges)},{left},{right},{min(v[1] for v in edges)},{max(v[3] for v in edges)}}};')
    emit('static const struct {const piano_path*label;unsigned percent;} piano_steps[]={')
    for key,label,pct in stages:emit(f'\t[PIANO_{key}]={{&path_status_{key},{pct}}}, /* {label} */')
    emit('};')
print(len(parts), 'paths,',sum(len(p[1])for p in parts),'edges')
