import sys,cv2,numpy as np
v=sys.argv[1]; cap=cv2.VideoCapture(f'FINALES/REPLICA_{v}_ES.mp4');fps=cap.get(5);n=int(cap.get(7));d=n/fps
ts=[float(x) for x in sys.argv[2:]] or list(np.linspace(1,d-1,12))
r=[]
for t in ts:
  cap.set(1,int(t*fps));_,f=cap.read();c=cv2.resize(f,(270,480));cv2.putText(c,f'{t:.1f}',(5,20),0,0.6,(0,255,255),2);r.append(c)
while len(r)%6: r.append(np.zeros_like(r[0]))
cv2.imwrite(f'PRUEBAS/hoja_final_{v}.jpg',np.vstack([np.hstack(r[i:i+6]) for i in range(0,len(r),6)]))
