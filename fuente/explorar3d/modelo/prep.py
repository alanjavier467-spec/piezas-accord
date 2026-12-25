import trimesh, numpy as np, cv2, pickle
s=trimesh.load('2018_honda_accord.glb')
Vs=[];Fs=[];UVs=[];off=0;tex=None
for n,g in s.geometry.items():
    Vs.append(np.asarray(g.vertices));Fs.append(np.asarray(g.faces)+off);UVs.append(np.asarray(g.visual.uv));off+=len(g.vertices)
    tex=g.visual.material.baseColorTexture
V=np.vstack(Vs)/1000.0;F=np.vstack(Fs);UV=np.vstack(UVs)
# decide frente: altura media a 0.9 m de cada punta
for sgn in (1,-1):
    m=(V[:,0]*sgn>1.3)&(V[:,0]*sgn<1.7)&(abs(V[:,1])<0.3)
    print('lado',sgn,'alto max',V[m,2].max())
tex=np.asarray(tex.convert('RGB'))
print(V.min(0),V.max(0),tex.shape)
pickle.dump((V,F,UV),open('out/raw.pkl','wb'));cv2.imwrite('out/tex.png',tex[:,:,::-1])
