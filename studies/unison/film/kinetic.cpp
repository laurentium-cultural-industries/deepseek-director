// UNISON. A 29-voice pendulum wave in a photographic light stage.
// Orthographic camera, analytic intersections, finite strings, one bounce between neighbours.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
using namespace std;
constexpr float pi=3.14159265359f;
constexpr int N=29;
struct V {
    float x,y,z;
    V operator+(V v)const{return {x+v.x,y+v.y,z+v.z};}
    V operator-(V v)const{return {x-v.x,y-v.y,z-v.z};}
    V operator*(float v)const{return {x*v,y*v,z*v};}
    float dot(V v)const{return x*v.x+y*v.y+z*v.z;}
};
float sat(float a){return min(1.f,max(0.f,a));}
float ease(float a){a=sat(a);return a*a*(3-2*a);}
float smooth(float a,float l,float r){return ease((a-l)/(r-l));}
V mix(V a,V b,float t){return a+(b-a)*t;}
struct Pix{unsigned char r,g,b;};
struct Bob {V p,up;float L;};
struct Camera {
 float yaw,elev,roll,width,tx,ty,light,shift;
 V center;
 V basis[3];
 void aim(){
    float a=yaw*pi/180,b=elev*pi/180,c=roll*pi/180;
    V right{cosf(a),0,sinf(a)},up{sinf(a)*sinf(b),cosf(b),-cosf(a)*sinf(b)};
    basis[0]=right*cosf(c)-up*sinf(c);
    basis[1]=up*cosf(c)+right*sinf(c);
    basis[2]=V{-sinf(a)*cosf(b),sinf(b),cosf(a)*cosf(b)};
 }
 V project(V p)const{return {p.dot(basis[0]),p.dot(basis[1]),p.dot(basis[2])};}
};
Bob swing(int i,double t){
    double freq=.5+i/40.,length=23.0/(freq*freq);
    double theta=asin(5.4/length)*sin(2*3.141592653589793*freq*t);
    V up={0,float(cos(theta)),float(-sin(theta))};
    return {{(i-14)*1.075f,float(length*(1-cos(theta))),float(length*sin(theta))},up,float(length)};
}
Camera camera(double &t,bool tall){
    float u=t>=20.?1.f:fmod(t,2.)*.5,e=ease(u);
    int s=int(t/2);
    Camera c{};
    c.tx=.5; c.ty=.5; c.shift=float(t)*.36;
    c.center=V{0,.4f,0};
    auto set=[&](float a,float b,float r,float w,float h,float l){
        c.yaw=a;c.elev=b;c.roll=r;c.width=tall?h:w;c.light=l;
    };
    if(s==0){ // introduce the lacquered lead
        t=.023+u*.285;
        set(70+9*e,12-18*u,-12+9*u,1.65+3.1*e,1.25+1.55*e,0);
        c.center=swing(0,t).p;c.tx=tall?.44:.39;c.ty=.55;
    } else if(s==1){
        set(20+10*e,46-22*e,(tall?75:6)-10*u,36-2*e,20-e,1);
    } else if(s==2){
        t=4.76+u*.42;
        set(74-9*u,9+15*e,tall?52:-23,12+3*u,8.9,0);
        c.center={-4+6*u,.5f,0};
    } else if(s==3){
        t=6.16+u*.55;
        set(-12+38*e,84-17*e,(tall?80:-13)+20*u,13.8-3*e,9,1);
        c.center={-9+15*e,.6f,0};
    } else if(s==4){
        t=8.3+u*.4;
        set(48+30*u,-9+4*e,(tall?35:-9)+18*u,19+3*e,11,0);
        c.ty=.67;
    } else if(s==5){
        t=9.89+u*.22;
        set(3-6*u,86-25*e,(tall?89:-1)+2*u,33.5,19.4,1);
    } else if(s==6){
        t=12+u*.61;
        set(-60-26*e,48+20*e,(tall?34:-22)-36*u,13-4*u,9-3*u,0);
        c.center={2-4*e,0,0};
    } else if(s==7){
        t=14.39+u*.21;
        set(-33+88*e,17-32*e,(tall?8:-25)+25*u,3.8-2.2*e,2.28-1.15*e,1);
        c.center=swing(0,t).p;
        c.tx=.33+.17*e;
    } else if(s==8){
        set(-22+35*e,47+24*e,(tall?70:-16)+26*u,31+5*u,21,0);
    } else {
        // End on axis. Slow the last half swing down to the instant of coincidence.
        t=20.-.625*(1-u)*(1-u);
        set(43+47*e,25*(1-e),(tall?60:-10)*(1-e),30-27.35*e,18-15.8*e,1);
        c.center=mix({0,.4,0},swing(0,t).p,e);
    }
    c.aim();return c;
}
V silver(V r,float light,float shift) {
    // Reflect a dark flag, an overhead diffusion cloth and two soft strip lights.
    float x=r.x+.14f*shift*r.z, y=r.y+.16f*r.x+.16f*shift, z=r.z-.14f*shift*r.x;
    float lum=19+118*smooth(y,.02,.93)+164*smooth(y,-.06,-.74);
    lum+=85*smooth(y,.03,.18)*smooth(y,.62,.18);
    lum-=114*smooth(y,.23,.305)*smooth(y,.66,.33);
    lum-=76*smooth(y,-.30,-.36)*smooth(y,-.87,-.385);
    lum+=110*smooth(y,-.84,-1.01);
    lum*=.66f+.34f*light;
    float box=smooth(x,-.21,-.29)*smooth(x,-.88,-.84)*smooth(y,.20,.28)*smooth(z,-.45,-.36);
    float strip=smooth(abs(x-.75f+.11f*y),.065,.018)*smooth(y,-.36,-.31)*smooth(z,-.22,-.16);
    float rim=smooth(z,-.37,-.99);
    float w=sat(.86f*box+.95f*strip+.66f*rim);
    lum*=1-.75f*smooth(z,.6,1)*smooth(y,.52,.12);
    return mix({lum*.976f+2,lum*1.002f+2,lum*1.04f+4},{266,267,269},w);
}
V paint(V n,V r,V env,float light){
    float d=sat(.42f+.56f*n.y-.34f*n.x+.18f*n.z);
    float spec=smooth(env.x,188,259)*(.16f+.27f*smooth(r.y,.1,.82));
    float edge=1-sat(n.z); edge*=edge;edge*=edge;
    V base{118+147*d+21*light,8+49*d*d,3+18*d};
    return mix(mix(base,env,spec),env,.68*edge);
}
struct Scene {
    int W,H; float scale,R;Camera c;Bob b[N];
    vector<float> depth;
    vector<Pix> image;
    Scene(int w,int h,double t):W(w),H(h),depth(w*h,-1e5),image(w*h){
        c=camera(t,w<h);
        scale=W/c.width; R=.481f*scale;
        for(int i=0;i<N;i++){
            auto x=swing(i,t);
            b[i]={c.project(x.p-c.center),c.project(x.up),x.L};
        }
        for(int y=0;y<H;y++){
            float dy=(float(y)/H-.385f);
            for(int x=0;x<W;x++){
                float dx=float(x)/W-.42f;
                float vign=dx*dx+dy*dy;
                float base=c.light?246-23*vign+dy*6:6+10*max(0.f,.85f-1.7f*vign)+2*dy;
                image[y*W+x]=rgb({base-1,base,base+(c.light?1:4)});
            }
        }
    }
    static Pix rgb(V p){
        return {(unsigned char)min(255.f,max(p.x,0.f)),(unsigned char)min(255.f,max(p.y,0.f)),(unsigned char)min(255.f,max(p.z,0.f))};
    }
    void put(int idx,float z,V col,float a){
        if(z<depth[idx]||a<=0)return;
        if(a<.999f) {
            Pix old=image[idx];
            col=mix({float(old.r),float(old.g),float(old.b)},col,a);
        }
        if(a>=.5)depth[idx]=z;
        image[idx]=rgb(col);
    }
    void line(V a,V e,float radius,float brightness){
        V v=e-a;
        float l=sqrtf(v.x*v.x+v.y*v.y);
        if(l<.0001f)return;
        float r=radius*scale, w=max(.55f,r);
        v=v*(1/l);
        bool swap=abs(v.x)>abs(v.y);
        if(swap){std::swap(a.x,a.y);std::swap(e.x,e.y);std::swap(v.x,v.y);}
        int n=swap?W:H, m=swap?H:W;
        int y0=max(0,int(min(a.y,e.y)-w-2)),y1=min(n-1,int(max(a.y,e.y)+w+2));
        for(int y=y0;y<=y1;y++){
            float cx=a.x+(y-a.y)*v.x/v.y;
            for(int x=max(0,int(cx-w*1.5f-1));x<=min(m-1,int(cx+w*1.5f+1));x++){
                float along=(x-a.x)*v.x+(y-a.y)*v.y;
                if(along<0||along>l)continue;
                float side=(x-cx)*v.y;
                float coverage=sat(w+.54f-abs(side))*sat(.55f+r);
                float f=(c.light?34:156)+brightness*(70+56*cosf(side/w*4.7f));
                put(swap?x*W+y:y*W+x,a.z+v.z*along,{f*.97f,f,f+4},coverage);
            }
        }
    }
    void render(int i){
        Bob o=b[i];
        V center={c.tx*W+o.p.x*scale,c.ty*H-o.p.y*scale,o.p.z*scale};
        V d={o.up.x*scale,-o.up.y*scale,o.up.z*scale};
        line(center,center+d*o.L,.0042f,.14f);
        line(center+d*(o.L-.045f),center+d*o.L,.038f,.47f);
        line(center+d*.452f,center+d*.518f,.033f,.8f);
        line(center+d*.519f,center+d*.56f,.019f,.58f);
        line(center+d*.508f,center+d*.515f,.035f,.04f);
        int x0=max(0,int(center.x-R-1)),x1=min(W-1,int(center.x+R+1));
        int y0=max(0,int(center.y-R-1)),y1=min(H-1,int(center.y+R+1));
        V rel[6]; float d2s[6];int ids[6],count=0;
        for(int j=max(0,i-3);j<=min(N-1,i+3);j++)if(j!=i){
            V v=(b[j].p-o.p)*(scale/R);
            if(v.dot(v)<118){
                rel[count]=v;ids[count]=j;d2s[count]=v.dot(v);count++;
            }
        }
        float inv=1/R;
        float shift=sin(c.shift+o.p.x*.12f+o.p.z*.065f+c.yaw*.013f);
        for(int y=y0;y<=y1;y++){
            float ny=(center.y-y)*inv;
            for(int x=x0;x<=x1;x++){
                float nx=(x-center.x)*inv;
                float dd=1-nx*nx-ny*ny;
                float a=sat(.5f+dd*R*.5f);
                if(a<=0)continue;
                float nz=sqrtf(max(0.f,dd));
                int p=y*W+x;
                float z=center.z+nz*R;
                if(z<depth[p])continue;
                V n{nx,ny,nz}, r{2*nx*nz,2*ny*nz,2*nz*nz-1};
                V env=silver(r,c.light,shift);
                float ao=1,limit=1e6;
                int hit=-1;
                for(int k=0;k<count;k++){
                    float nd=rel[k].dot(n);
                    float dist=d2s[k]-2*nd+1;
                    ao-=.48f*sat((nd-1)/dist)/dist;
                    float proj=rel[k].dot(r)-nz;
                    if(proj<0||proj>limit+1) continue;
                    float disc=proj*proj-dist+1;
                    if(disc<=0)continue;
                    float near=proj-sqrtf(disc);
                    if(near>0&&near<limit){limit=near;hit=k;}
                }
                if(hit>=0){
                    V normal=n+r*limit-rel[hit];
                    V reflected=r-normal*(2*r.dot(normal));
                    V bounce=silver(reflected,c.light,shift);
                    if(!ids[hit])bounce=paint({normal.x,normal.y,-r.dot(normal)},reflected,bounce,c.light);
                    env=mix(env,bounce,.88f);
                }
                if(!i) env=paint(n,r,env,c.light);
                put(p,z,env*max(.48f,ao),a);
            }
        }
    }
};
int main(int argc,char**argv){
    if(argc<5)return 2;
    int w=atoi(argv[1]),h=atoi(argv[2]),step=argc>5?atoi(argv[5]):1;
    int start=atoi(argv[3]),end=atoi(argv[4]),q=argc>6?atoi(argv[6]):1;
    if(start<0||end>601||step<1||w<16||h<16||w>4096||h>4096||q<1||q>4)return 3;
    #pragma omp parallel for ordered schedule(dynamic,1)
    for(int j=0;j<(end-start+step-1)/step;j++){
        int f=start+j*step;
        vector<Pix> out;
        vector<unsigned short> acc;
        if(q>1)acc.assign(w*h*3,0);
        for(int l=0;l<q;l++){
            double sub=f%60==0?0:((l+.5)/q-.5)*.45;
            Scene sc(w,h,(f+sub)/30.);
            for(int i=N-1;i>=0;i--)sc.render(i);
            if(q>1){
                auto src=(unsigned char*)sc.image.data();
                for(int i=0;i<w*h*3;i++)acc[i]+=src[i];
            }
            if(l==q-1)out.swap(sc.image);
        }
        if(q>1){
            auto dst=(unsigned char*)out.data();
            for(int i=0;i<w*h*3;i++)dst[i]=(acc[i]+q/2)/q;
        }
        #pragma omp ordered
        {
            if(f%60==0)fprintf(stderr,"frame %d\n",f);
            if(fwrite(out.data(),3,w*h,stdout)!=(size_t)w*h)exit(4);
        }
    }
}
