import numpy as np, cv2, pickle, sys
V0,F,UV=pickle.load(open('out/raw.pkl','rb'))
V=np.stack([V0[:,1],V0[:,2],V0[:,0]],1)   # X izq, Y arriba, Z frente
low=V[V[:,1]<0.6]; print('ancho bajo',low[:,0].min(),low[:,0].max())
tex=cv2.imread('out/tex.png')
c=UV[F].mean(1); H,W=tex.shape[:2]
col=tex[np.clip(((1-c[:,1])*H).astype(int),0,H-1),np.clip((c[:,0]*W).astype(int),0,W-1)]
pickle.dump((V,F,UV,col),open('out/mesh.pkl','wb'))
S=400  # px por metro
def view(name,ax_h,ax_v,ax_d,sgn_h=1,sgn_d=1,grid=0.25):
    h=V[:,ax_h]*sgn_h; v=V[:,ax_v]; d=V[:,ax_d]*sgn_d
    x0,x1=h.min()-0.1,h.max()+0.1; y0,y1=v.min()-0.1,v.max()+0.1
    w,hh=int((x1-x0)*S),int((y1-y0)*S)
    img=np.full((hh,w,3),200,np.uint8)
    P=np.stack([(h-x0)*S,(y1-v)*S],1)
    order=np.argsort(d[F].mean(1))        # lejos primero
    n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); 
    facing=n[:,ax_d]*sgn_d>0
    for i in order:
        if not facing[i]: continue
        cv2.fillConvexPoly(img,P[F[i]].astype(np.int32),col[i].tolist())
    g=np.arange(np.ceil(x0/grid)*grid,x1,grid)
    for gx in g:
        px=int((gx-x0)*S); cv2.line(img,(px,0),(px,hh),(0,160,255) if abs(gx%1)<1e-6 else (120,200,255),1)
        cv2.putText(img,f'{gx*sgn_h:.2f}',(px+2,12),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,0,255),1)
    for gy in np.arange(np.ceil(y0/grid)*grid,y1,grid):
        py=int((y1-gy)*S); cv2.line(img,(0,py),(w,py),(0,160,255) if abs(gy%1)<1e-6 else (120,200,255),1)
        cv2.putText(img,f'{gy:.2f}',(2,py-2),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,0,255),1)
    cv2.imwrite(f'out/v_{name}.jpg',img,[cv2.IMWRITE_JPEG_QUALITY,85]); print(name,img.shape)
view('izq',2,1,0,sgn_h=-1,sgn_d=1)     # mirando el lado izquierdo: frente a la izquierda de la imagen -> h=-Z
view('der',2,1,0,sgn_h=1,sgn_d=-1)
view('arriba',2,0,1,sgn_h=-1,sgn_d=1)
view('frente',0,1,2,sgn_h=-1,sgn_d=1)
view('atras',0,1,2,sgn_h=1,sgn_d=-1)
