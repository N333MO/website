"""Turns the two renders into a seamless 16 s loop with drifting fog, swaying trees and falling ash."""
import numpy as np, cv2, subprocess
W,H,FPS,SECS=1920,1080,24,16; N=FPS*SECS
rng=np.random.default_rng(5)
img=cv2.imread("beauty.png").astype(np.float32)/255
dep=cv2.imread("depth.png",cv2.IMREAD_UNCHANGED).astype(np.float32)
if dep.ndim==3: dep=dep[...,0]
dist=cv2.GaussianBlur(dep/65535*90,(0,0),1.2)

def periodic(beta,sx=1.0):
    fy=np.fft.fftfreq(H)[:,None]; fx=np.fft.fftfreq(W)[None,:]
    f=np.sqrt((fx*sx)**2+fy**2); f[0,0]=1
    spec=(rng.normal(size=(H,W))+1j*rng.normal(size=(H,W)))/f**beta; spec[0,0]=0
    spec[f<.0015]=0
    a=np.fft.ifft2(spec).real.astype(np.float32); a=(a-a.mean())/a.std()
    return np.clip(a*.28+.5,0,1)
n1,n2=periodic(2.0,2.5),periodic(2.2,2.0)
xx,yy=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32))
fogcol=np.array([188,186,180],np.float32)/255                # BGR
haze=1-np.exp(-np.maximum(dist-5,0)*.034)
band=np.exp(-((yy-H*.67)/(H*.14))**2)*np.clip((dist-5)/14,0,1)  # low mist
up=np.clip(1-yy/(H*.6),0,1)*np.clip(1-(dist-60)/30,0,1)
vx=(xx-W/2)/(W/2); vy=(yy-H/2)/(H/2); vig=(1-.34*np.clip(vx*vx*.8+vy*vy*.7-.15,0,1))[...,None]

P=520
pz=rng.random(P); p0x=rng.random(P)*W; p0y=rng.random(P)*H; laps=rng.integers(1,3,P); ph=rng.random(P)*6.283

ff=subprocess.Popen(["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
    "-c:v","libx264","-preset","slow","-crf","25","-pix_fmt","yuv420p","-movflags","+faststart","forest.mp4"],stdin=subprocess.PIPE)
for i in range(N):
    t=i/N; w=2*np.pi*t
    dx=up*(3.2*np.sin(3*w+xx*.006+yy*.004)+1.4*np.sin(7*w+xx*.017))
    fr=cv2.remap(img,xx+dx.astype(np.float32),yy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    a=np.roll(n1,int(round(t*W)),1); b=np.roll(n2,-int(round(t*W)),1)
    f=np.clip(haze*(.72+.55*a)+band*np.clip(b*1.5-.35,0,1)*.75,0,.97)[...,None]
    fr=fr*(1-f)+fogcol*f
    fr*=vig*(1+.02*np.sin(2*w))
    lay=np.zeros((H,W),np.float32)
    y=(p0y+t*H*laps)%H; x=(p0x+22*np.sin(w*2+ph))%W
    for k in range(P):
        cv2.circle(lay,(int(x[k]),int(y[k])),1 if pz[k]<.93 else 3,float(.25+.55*pz[k]),-1,cv2.LINE_AA)
    lay=cv2.GaussianBlur(lay,(0,0),.7)[...,None]
    fr=fr*(1-lay)+.88*lay
    out=(np.clip(fr,0,1)*255).astype(np.uint8)
    if i==0: cv2.imwrite("poster.jpg",out,[cv2.IMWRITE_JPEG_QUALITY,86])
    ff.stdin.write(out.tobytes())
ff.stdin.close(); ff.wait()
