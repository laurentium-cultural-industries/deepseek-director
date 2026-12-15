#!/usr/bin/env python3
"""FOLIO / Laurentium Cultural Industries. A procedural film in six movements.
python -B folio.py --boards for the proof sheet, python -B folio.py for the negative.
Dependencies: Python, Pillow with FreeType, GCC with OpenMP, FFmpeg with libx264.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import argparse, subprocess as sp, os, time

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'outputs'
OUT.mkdir(exist_ok=True)
os.environ['TMPDIR']=str(OUT)
os.environ['OMP_NUM_THREADS']='3'

def set_type(word,size,weight,track):
    f=ImageFont.truetype(str(ROOT/'fonts'/('Geist-'+weight+'.ttf')),size)
    im=Image.new("L",(size*len(word),size*2))
    d=ImageDraw.Draw(im)
    x=size*.1
    for a in word:
        d.text((round(x),0),a,255,font=f)
        x+=f.getlength(a)+size*track
    return im.crop(im.getbbox())

def art():
    label=Image.new("L",(4096,2048))
    p=set_type('FOLIO',1312,'Bold',-.055)
    p=p.resize((3650,round(3650*p.height/p.width)),Image.Resampling.LANCZOS)
    label.paste(p,((label.width-p.width)//2,(label.height-p.height)//2))
    (OUT/'cover.raw').write_bytes(label.tobytes())
    # Find the printed spine inside the I.
    xproj=label.getprojection()[0]
    edges=[x for x in range(1,len(xproj)) if xproj[x]!=xproj[x-1]]
    print("Type bounds",edges,flush=True)
    lock=Image.new("L",(3840,2160))
    for i,word in enumerate(['Laurentium','Cultural','Industries']):
        txt=set_type(word,268,'Medium',-.055)
        lock.paste(txt,(1530,740+238*i))
    (OUT/'signature.raw').write_bytes(lock.tobytes())
    return [2653,2861]

SOURCE=r"""
#include <algorithm>
#include <cmath>
#include <vector>
#include <fstream>
#include <iostream>
#include <chrono>
using namespace std;
constexpr double PI=3.141592653589793;
double sat(double x){return clamp(x,0.,1.);}
double s(double a,double b,double t){t=sat((t-a)/(b-a));return t*t*(3-2*t);}
double bell(double x){return exp(-x*x);}
double mix(double a,double b,double t){return a+(b-a)*t;}
struct V{
 double x,y,z;
 V operator+(V p)const{return {x+p.x,y+p.y,z+p.z};}
 V operator-(V p)const{return {x-p.x,y-p.y,z-p.z};}
 V operator*(double a)const{return {x*a,y*a,z*a};}
 V rx(double a)const{return {x,y*cos(a)-z*sin(a),y*sin(a)+z*cos(a)};}
 V ry(double a)const{return {x*cos(a)+z*sin(a),y,z*cos(a)-x*sin(a)};}
 V rz(double a)const{return {x*cos(a)-y*sin(a),y*cos(a)+x*sin(a),z};}
 double dot(V p)const{return x*p.x+y*p.y+z*p.z;}
 V cross(V p)const{return {y*p.z-z*p.y,z*p.x-x*p.z,x*p.y-y*p.x};}
 V unit()const{return *this*(1/sqrt(dot(*this)+1e-21));}
};
using byte_t=unsigned char;
int W,H,AA,iw,ih,red1,red2;
byte_t cover[4096*2048],signature[3840*2160];
struct C{float r,g,b,a;
 C operator+(C p)const{return {r+p.r,g+p.g,b+p.b,a+p.a};}
 C operator-(C p)const{return {r-p.r,g-p.g,b-p.b,a-p.a};}
 C operator*(float x)const{return {r*x,g*x,b*x,a*x};}
};
struct Pt{
 float x,y,z,u,v; C c;
 Pt operator+(Pt p)const{return {x+p.x,y+p.y,z+p.z,u+p.u,v+p.v,c+p.c};}
 Pt operator-(Pt p)const{return {x-p.x,y-p.y,z-p.z,u-p.u,v-p.v,c-p.c};}
 Pt operator*(float f)const{return {x*f,y*f,z*f,u*f,v*f,c*f};}
};
static inline int byteval(float x){return int(min(255.f,max(x,0.f)));}
static inline unsigned rgb(float r,float g,float b){return (byteval(r)<<16)|(byteval(g)<<8)|byteval(b);}
struct Pixel{float z; unsigned col;};
struct Scene{
 double t; vector<Pixel> pix;
 double zoom=1, tx=0,ty=0,roll=0;
 bool flat=false;
 Scene():pix(W*H){}
 void tri(Pt a,Pt b,Pt c,int ink){
    if((a.y<0&&b.y<0&&c.y<0)||(a.y>=H&&b.y>=H&&c.y>=H)||(a.x<0&&b.x<0&&c.x<0)||(a.x>=W&&b.x>=W&&c.x>=W))return;
    if(a.y>b.y)swap(a,b);
    if(b.y>c.y)swap(b,c);
    if(a.y>b.y)swap(a,b);
    if(c.y-a.y<1e-6)return;
    Pt side=(c-a)*(1/(c.y-a.y));
    Pt diff=b-(a+side*(b.y-a.y));
    if(abs(diff.x)<1e-6)return;
    Pt dx=diff*(1/diff.x);
    auto span=[&](Pt d,Pt e){
      int y0=max(0,int(ceil(d.y))),y1=min(H,int(ceil(e.y)));
      if(y0>=y1)return;
      Pt sy=(e-d)*(1/(e.y-d.y));
      for(int y=y0;y<y1;y++){
         Pt l=a+side*(y-a.y),r=d+sy*(y-d.y);
         if(l.x>r.x)swap(l,r);
         int x0=max(0,int(ceil(l.x))),x1=min(W,int(ceil(r.x)));
         Pt p=l+dx*(x0-l.x);
         Pixel *buf=pix.data()+y*W;
         for(int x=x0;x<x1;x++){
           if(p.z>buf[x].z){
             auto col=p.c;
             if(ink){
               int u=clamp(int(p.u*4096),0,4095),v=clamp(int(p.v*2048),0,2047);
               int v0=cover[v*4096+u];
               if(v0){
                float a=v0/255.f;
                if(u>=red1&&u<red2){col.r*=1+.04f*a; col.g*=1-.80f*a; col.b*=1-.94f*a;}
                else col=col*(1-.96f*a);
               }
             }
             buf[x]={p.z,rgb(col.r,col.g,col.b)};
           }
           p=p+dx;
         }
      }
    };
    span(a,b);span(b,c);
 }
 // The trim is a separate bevel ring on each page. The inner falloff models
 // diffuse light trapped between neighbouring sheets.
 template<class Shape, class Shade>
 void paper(int m,int n,double red,int ink, Shape shape, Shade shade,double trim=.0025){
   vector<Pt> row(m+3);
   for(int j=0;j<=n+2;j++){
     double v=j==0?0:j==n+2?1:mix(trim,1-trim,double(j-1)/n);
     Pt last{},above{};
     for(int i=0;i<=m+2;i++){
       double u=i==0?0:i==m+2?1:mix(trim,1-trim,double(i-1)/m);
       V pos=shape(u,v);
       V norm=(shape(u+.0001,v)-pos).cross(shape(u,v+.0001)-pos).unit();
       if(norm.dot(V{0,0,7}-pos)<0)norm=norm*(-1);
       double key=norm.dot({-.42,-.61,.68});
       double shine=pow(max(0.,norm.dot({-.24,-.35,.905})),33);
       double ao=shade(u,v);
       double light=(.54+.49*max(-.48,key)+.115*shine+.105*pow(1-abs(norm.z),4))*(1-.065*pos.y-.032*pos.x);
       double k=12+240*ao*light;
       if(i==0||i==m+2||j==0||j==n+2)k=192+57*ao;
       double h=sat((k-110)/155);
       double rr=mix(k*.99,k*.95+46,red);
       double gg=mix(k,k*.117+h*h*24,red);
       double bb=mix(k*1.012+5*(1-h),k*.028+5+h*h*10,red);
       V p=pos.rz(roll);
       double f=zoom*7/(7-p.z);
       Pt a{float((p.x*f+tx)*.5*H+W*.5-.5),float((p.y*f+ty+1)*.5*H-.5),float(f),float(u),float(v),{float(rr),float(gg),float(bb),0}};
       if(i&&j){tri(above,row[i],a,ink);tri(above,a,last,ink);}
       above=row[i];row[i]=last=a;
     }
   }
 }
 void opening(double q){
    double align=s(.4,2.08,q),furl=s(3.1,4,q);
    zoom=1.07+1.38*(1-align)-.2*furl-.054*q;
    roll=-.36*(1-align)+.17*furl;
    tx=-.94*(1-align);
    double turn=.36*(1-align)-.47*furl;
    double curl=(.38+.26*sin(q*4))*(1-align)+.037+.16*furl;
    paper(104,48,0,1,[&](double u,double v){
       double x=3.22*(u-.5), y=1.61*(v-.5),a=x*.94+y*.4;
       double z=curl*sin(2.4*a-q*4.6)+.13*(1-align)*cos(x*3+y*2);
       return V{x*(1-.3*curl),y,z}.ry(turn).rx(-.26*(1-align)+.32*furl);
    },[&](double u,double v){return 1.06-.33*(1-align)*bell((u-.5*q-.28)*4);},.001);
 }
 void fan(double q,bool close=false){
    double grow=s(0,2.35,q),glide=s(1,4,q);
    double pose=.78*grow+.22*s(1.18,3.3,q);
    zoom=.654-.22*grow+.046*glide+1.27*s(3.11,4.36,q);
    roll=.17-.76*glide;
    tx=.32*pose;ty=-.21*pose;
    if(close){zoom=1.45+q*.82;roll=-.72+q;tx=1.51;ty=-.05;}
    for(int i=49;i>=0;i--){
      double r=i/49.;
      double a=pose*r*3.75;
      double pivot=-1.61;
      double red=s(.077,.039,abs(r-(.22+.52*s(.1,3.72,q))));
      auto shape=[&](double u,double v){
         double x=u*3.22;
         double y=1.61*(v-.5);
         double z=(.197-.085*grow)*sin(2.4*((x-1.61)*.94+y*.4)-18.4+.9*q)-r*(.04+.19*grow);
         V p=V{x,y,z}.ry(a);
         return (p+V{pivot+1.3*grow,0,0}).ry(-.47+.18*grow-.41*glide).rx(.32+.56*grow-.64*glide);
      };
      // Move the hinge out as leaves separate.
      paper(18,9,red,i==0,shape,[&](double u,double v){
        if(i==0)return .985;
        double edge=min({1-u,v,1-v});
        return .09+.60*pow(u,1.2)+.41*exp(-edge*12);
      });
    }
 }
 void wave(double q,bool close=false){
    double wide=s(0,1.64,q);
    zoom=.708+1.14*(1-wide)+.12*sin(q*1.6)+.88*s(2.94,4.35,q);
    roll=-.19+.31*s(0,3,q);
    tx=.43*(1-wide)-.64*s(2.9,4,q);
    if(close){zoom=1.38+q*1.35;roll=.31-.9*q;tx=0;}
    double phase=(q-.3)*2.54;
    double orbit=.55*cos(1.27*q+.36);
    for(int i=0;i<=74;i++){
       double r=i/74.,x=(r-.5)*4.52;
       double col=s(.065,.036,abs(r-(.21+.61*s(.08,3.94,q))));
       auto shape=[&](double u,double v){
         double a=2.55*x-phase;
         double b=(v-.5)*1.61,c=(u-.5)*.87;
         double y=.57*sin(a+b*.84)+c;
         double z=b+.24*cos(a*.67)+.1*sin(c*3+a);
         return V{x+.12*sin(b*2.3+q)+.11*c,y,z}.ry(orbit).rx(.43+.23*sin(q*1.8));
       };
       paper(10,13,col,0,shape,[&](double u,double v){
           double d=min({u,1-u,v,1-v});
           return .11+1.12*exp(-d*8.3)+.14*v;
       },.003);
    }
 }
 void wheel(double q,bool close=false){
    double wide=s(-.3,1.32,q),end=s(2.8,4.29,q);
    zoom=.635+2.07*(1-wide)+.065*cos(q*1.02)+2.18*end;
    roll=-q*.37-.61*end;tx=.56*(1-wide)-.55*end;
    double orbit=-.85+1.51*s(.12,4,q);
    if(close){zoom=2.36+q*.57;roll=-q*1.24;tx=-.5;orbit=-.31;}
    for(int i=0;i<66;i++){
       double a=2*PI*i/66;
       double col=s(.41,.34,abs(remainder(a-1.19+q*.71,2*PI)));
       auto shape=[&](double u,double v){
          double b=(u-.5)*.77, c=(v-.5)*.59;
          double w=1.5*a-.96*q;
          double r=1.01+b*cos(w)-c*sin(w);
          double z=b*sin(w)+c*cos(w);
          double phi=a+.89*(r-1)+.56*z+.19*sin(a*3-q*1.86);
          return V{r*cos(phi),r*sin(phi),z+.18*sin(2*a-q*1.29)}.rx(.49*cos(q*1.12)).ry(orbit);
       };
       paper(13,11,col,0,shape,[&](double u,double v){
          double d=min({u,1-u,v,1-v});
          return .13+1.04*exp(-d*7.6)+.15*u;
       },.0036);
    }
 }
 void resolve(double q){
    // The final red folios settle into a three-leaf insignia.
    double arrive=s(.02,1,q);
    zoom=1+2.8*(1-arrive);
    tx=-.795*arrive;
    roll=-.76*(1-arrive);
    for(int i=2;i>=0;i--){
      double f=s(.08*i,.84+.08*i,q);
      paper(12,16,1,0,[&](double u,double v){
        V p{.086*(u-.5)+.122*(i-1)-.156*(v-.5),.523*(v-.5),0};
        V b{.57*(u-.5)+.32*(i-1),1.22*(v-.5),.3*sin(u*3+v*1.7)+.18*i};
        return b.ry((i-1)*.82)*(1-f)+p*f;
      },[&](double u,double v){return .96-(1-f)*.64*v;},.001);
    }
 }
 void frame(int id,byte_t* out){
   t=id/30.;
   bool day=(t>=8&&t<12)||(t>=17&&t<18)||(t>=19);
   fill(pix.begin(),pix.end(),Pixel{-1,0});
   if(t<4)opening(t);
   else if(t<8)fan(t-4);
   else if(t<12)wave(t-8);
   else if(t<16)wheel(t-12);
   else if(t<17)wheel(t-16,true);
   else if(t<18)wave(t-17+1.1,true);
   else if(t<18.5)fan(t-18+2,true);
   else if(t<19)wheel(t-18.5+2,true);
   else resolve(t-19);
   double reveal=s(19.5,20,t);
   for(int y=0;y<ih;y++){
      float v=(y-ih*.5f)/ih;
      unsigned seed=(y*442123U+id*43121U)^0x91381;
      for(int x=0;x<iw;x++){
        float u=(x-iw*.5f)/iw;
        float k=day?245-22*(v+.17f)-34*(u*u+v*v):12-7*(u*u+v*v)-7*v;
        if(t>=19)k=k+(249-k)*s(19,20,t);
        if(t>19.5){
          int a=x*3840/iw,b=y*2160/ih+int(138*(1-reveal));
          if(b<2160&&a<1530+reveal*1830)
            k-=signature[b*3840+a]*(k-11)/255.;
        }
        int r=0,g=0,b=0,count=0;
        if(AA==1){
           auto p=pix[y*W+x];
           if(p.z<0){count=1;}else{r=p.col>>16;g=(p.col>>8)&255;b=p.col&255;}
        }else for(int j=0;j<AA;j++)for(int i=0;i<AA;i++){
           auto p=pix[(y*AA+j)*W+x*AA+i];
           if(p.z<0){count++;continue;}
           r+=p.col>>16;g+=(p.col>>8)&255;b+=p.col&255;
        }
        seed=1664525*seed+1013904223;
        float noise=((seed>>24)-127.f)*.016f;
        float cool=t>=19?0.f:1.3f;
        float w=AA==1?1.f:.25f;
        *out++=byteval((r+(k-cool)*count)*w+noise);
        *out++=byteval((g+k*count)*w+noise);
        *out++=byteval((b+(k+cool*1.5f)*count)*w+noise);
      }
   }
 }
};
int main(int argc,char** argv){
    iw=atoi(argv[1]); ih=iw*9/16; AA=atoi(argv[2]);W=iw*AA;H=ih*AA;
    red1=atoi(argv[3]);red2=atoi(argv[4]);
    ifstream("cover.raw",ios::binary).read((char*)cover,sizeof cover);
    ifstream("signature.raw",ios::binary).read((char*)signature,sizeof signature);
    int bytes=iw*ih*3;
    vector<byte_t> out(3*bytes);
    vector<int> frames;
    for(int i=5;i<argc;i++)frames.push_back(atoi(argv[i]));
    if(frames.empty())for(int i=0;i<720;i++)frames.push_back(i);
    auto start=chrono::steady_clock::now();
    vector<Scene> scenes(3);
    for(int j=0;j<int(frames.size());j+=3){
       int n=min(3,int(frames.size())-j);
       if(j>=603 && frames.size()==720){fwrite(out.data(),bytes,n,stdout);continue;}
       #pragma omp parallel for num_threads(3)
       for(int i=0;i<n;i++)scenes[i].frame(frames[i+j],out.data()+i*bytes);
       fwrite(out.data(),bytes,n,stdout);
       if((j+n)%15==0 || j==0)cerr<<j+n<<" frames, "<<chrono::duration<double>(chrono::steady_clock::now()-start).count()<<" s"<<endl;
    }
}
"""

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--boards',action='store_true')
    p.add_argument('--aa',type=int,choices=[1,2],default=1)
    p.add_argument('--frames',nargs='+',type=int)
    a=p.parse_args()
    bounds=art()
    if not (OUT/"expose3").exists() or (OUT/"expose3").stat().st_mtime < Path(__file__).stat().st_mtime:
        sp.run(['g++','-x','c++','-','-std=c++17','-fopenmp','-march=native','-O2','-ffast-math','-o','expose3'],input=SOURCE.encode(),cwd=OUT,check=True)
    width=448 if a.boards else 1920
    height=width*9//16
    command=['./expose3',str(width),'2' if a.boards else str(a.aa),*map(str,bounds)]
    if a.boards or a.frames:
        frames=a.frames or [0,16,32,48,72,108,120,136,150,165,180,208,225,239,240,264,288,310,330,359,360,375,397,423,450,470,480,503,510,534,542,558,570,583,592,600]
        cols=6 if a.boards else 1
        board=Image.new('RGB',(width*cols,height*((len(frames)+cols-1)//cols)))
        with sp.Popen(command+list(map(str,frames)),cwd=OUT,stdout=sp.PIPE) as proc:
            for i in range(len(frames)):
                img=Image.frombytes('RGB',(width,height),proc.stdout.read(width*height*3))
                board.paste(img,(i%cols*width,i//cols*height))
        board.save(OUT/('boards.jpg' if a.boards else 'frames.jpg'),quality=94)
    else:
        with sp.Popen(command,stdout=sp.PIPE,cwd=OUT) as proc:
            sp.run(['ffmpeg','-v','error','-y','-f','rawvideo','-s','1920x1080','-r','30','-pix_fmt','rgb24','-i','pipe:0','-filter_threads','1','-vf','scale=in_range=full:out_range=limited:out_color_matrix=bt709,format=yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:v','libx264','-threads','1','-preset','veryfast','-crf','16','-movflags','+faststart','picture.mp4'],cwd=OUT,stdin=proc.stdout,check=True)
        assert proc.returncode==0
if __name__=='__main__':
    main()
