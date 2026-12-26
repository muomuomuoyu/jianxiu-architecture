from 拍摄 import *
view.cams['001']['补间']=((-104.892,-131.52,6.102),(-104.435,-129.732,6.680),157,0,1344,810)
view.cams['104']['补间']=((182.852,-49.222,10.367),(181.568,-48.855,10.821),145,0,1344,810)
heroes={'001':'001 旧彩 / 侧面补间.028','104':'104 3檐2面2·补Xni'}
def settings(k,label):
 c=view.settings(k,label);c['texLimit']=2048
 c.update(device='CPU',denoise='OPENIMAGEDENOISE',tile=512,samples=16)
 return c
