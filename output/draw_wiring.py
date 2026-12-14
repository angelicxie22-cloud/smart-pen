from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

OUT=Path(__file__).parent
im=Image.new('RGB',(1900,1440),'#f7f9fb'); d=ImageDraw.Draw(im)
FONT='/System/Library/Fonts/Supplemental/Arial Unicode.ttf'
def text(x,y,s,size=28,fill='#183040'):
    d.text((x,y),s,font=ImageFont.truetype(FONT,size),fill=fill)
def line(points,color='#253441',width=6): d.line(points,fill=color,width=width)
def box(rect,fill,outline=None,r=18): d.rounded_rectangle(rect,radius=r,fill=fill,outline=outline,width=3)
red='#d83838'; black='#283644'; colors=['#aa7100','#1975c5','#854aba']
text(65,35,'智能笔｜三个 FSR400 的正确接线图',54)
text(65,112,'配件：FSR400 × 3 + 10kΩ 电阻 × 3；电脑通过 USB 给板子供电。',30)
box((45,180,655,1060),'white')
text(75,205,'① 找到板上的 5 个接线位置',32)
text(95,260,'正面朝上，USB 接口朝上',26)
box((235,350,465,890),'#203a3c'); box((290,300,410,410),'#b6c1c9')
text(310,323,'USB',28)
box((275,430,425,700),'#e4e8ea')
text(301,480,'XIAO',30); text(287,535,'nRF52840',23); text(303,585,'Sense',27)
left=['A0 / D0','A1 / D1','A2 / D2','D3','D4','D5','D6']
right=['5V 不接','GND','3V3','D10','D9','D8','D7']
for i in range(7):
    y=420+i*66
    for x in [250,450]:
        d.ellipse((x-12,y-12,x+12,y+12),fill='#eacb70')
        d.ellipse((x-5,y-5,x+5,y+5),fill='#f7f9fb')
    c=colors[i] if i<3 else '#94a0a7'
    line([(210,y),(237,y)],c); text(70,y-19,left[i],26,c)
    c=black if i==1 else red if i==2 else '#94a0a7'
    line([(464,y),(495,y)],c); text(505,y-18,right[i],25,c)
text(80,925,'只使用：A0、A1、A2、3V3、GND',26)
text(80,975,'倾斜传感器已在 Sense 板上，无需接线。',23)

box((685,180,1855,1060),'white')
text(720,205,'② 三路分别连接：每个圆点都是“三线汇合点”',32)
text(720,260,'图中同名的 3V3 接到同一处；同名的 GND 也接到同一处。',25)
for i in range(3):
    y=405+i*220; c=colors[i]
    text(720,y-76,f'{i+1} 号 FSR400 → A{i}（'+['拇指','食指','中指'][i]+'接触点）',29,c)
    text(730,y-24,'3V3',28,red)
    line([(820,y),(895,y)],red)
    # FSR is a two-terminal component; wires terminate at its two edges.
    d.ellipse((895,y-40,975,y+40),fill='#27313b',outline='#73808a',width=3)
    text(910,y-18,'FSR',20,'white')
    line([(975,y),(1190,y)],c)
    d.ellipse((1179,y-11,1201,y+11),fill=c)
    line([(1190,y),(1330,y)],c)
    box((1330,y-23,1470,y+23),'#f3deba','#a88955',5)
    text(1350,y-18,'10kΩ',24)
    line([(1470,y),(1655,y)],black); text(1675,y-23,'GND',28,black)
    line([(1190,y),(1190,y+75)],c)
    box((1120,y+75,1260,y+123),'#eef2f7',c,10)
    text(1152,y+79,f'A{i}',29,c)
    text(1300,y+72,'这根线接左图同名孔',24,c)
text(725,1010,'注意：A0、A1、A2 的汇合点互不相连。',27,red)

box((45,1090,1855,1390),'#e7f2ef')
text(75,1110,'③ 以第 1 路为例，实际只做这三步',34)
text(80,1175,'1. FSR 的一脚接 3V3。',29)
text(80,1230,'2. FSR 的另一脚、电阻的一脚、去 A0 的线：三者接在同一个点。',29)
text(80,1285,'3. 电阻剩下的一脚接 GND。另两路照做，把 A0 换成 A1、A2。',29)
text(80,1340,'FSR 和电阻都不分正负。接线时拔掉 USB；每一路都要有自己的 10kΩ 电阻。',25)
im.save(OUT/'FSR400三路接线图-核对版.png')
