/* Orthographic CPU visibility buffer for the service manual.
   Input positions are in square pixels, x right, y down, z toward viewer.
   A non-antialiased ID buffer is kept for geometric labels and visibility tests. */
#include <math.h>
#include <stdint.h>
#ifdef _WIN32
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#endif
typedef struct { float x,y,z; } Point;

EXPORT void draw(int w, int h, const Point *p, const int32_t *indices, int faces, int id,
                 float *depth, float *light, int32_t *owner) {
    for (int k=0;k<faces;++k) {
        Point a=p[indices[3*k]], b=p[indices[3*k+1]], c=p[indices[3*k+2]];
        float ux=b.x-a.x, uy=b.y-a.y, uz=b.z-a.z;
        float vx=c.x-a.x, vy=c.y-a.y, vz=c.z-a.z;
        float nx=uy*vz-uz*vy, ny=uz*vx-ux*vz, nz=ux*vy-uy*vx;
        if (fabsf(nz)<1.e-6f) continue;
        int x0=(int)ceilf(fmaxf(0,fminf(a.x,fminf(b.x,c.x))));
        int y0=(int)ceilf(fmaxf(0,fminf(a.y,fminf(b.y,c.y))));
        int x1=(int)floorf(fminf((float)w-1,fmaxf(a.x,fmaxf(b.x,c.x))));
        int y1=(int)floorf(fminf((float)h-1,fmaxf(a.y,fmaxf(b.y,c.y))));
        if (x0>x1 || y0>y1) continue;
        float len=copysignf(sqrtf(nx*nx+ny*ny+nz*nz),nz);
        float dl=fmaxf(0,(-.431f*nx-.549f*ny+.715f*nz)/len);
        float rim=fmaxf(0,(.88f*nx+.13f*ny+.43f*nz)/len);
        float shine=fmaxf(0,(-.21f*nx-.351f*ny+.91f*nz)/len);
        float L=.575f + .475f*dl + .26f*rim*rim + .135f*powf(shine,25);
        float d=1/nz;
        for (int y=y0;y<=y1;++y) {
            for (int x=x0;x<=x1;++x) {
                float u=((x-a.x)*vy-(y-a.y)*vx)*d;
                float v=((y-a.y)*ux-(x-a.x)*uy)*d;
                if (u<-.00002f || v<-.00002f || u+v>1.00002f) continue;
                int at=x+y*w;
                float z=a.z+u*uz+v*vz;
                if (z<=depth[at]) continue;
                owner[at]=id; depth[at]=z; light[at]=L;
            }
        }
    }
}

EXPORT void shade(int w,int h,const float *depth,const float *light,const int32_t *owner,
                  const uint8_t *colors,uint8_t *rgb) {
    const int dx[]={1,-1,0,0,1,-1,1,-1};
    const int dy[]={0,0,1,-1,1,-1,-1,1};
    const int rad[]={1,3,7,15,29};
    for (int y=0;y<h;++y) for (int x=0;x<w;++x) {
        int k=x+w*y,id=owner[k];
        if (!id) {
            rgb[3*k]=255; rgb[3*k+1]=255; rgb[3*k+2]=255;
            continue;
        }
        int edge=0; float occ=0;
        for (int a=0;a<8;++a) {
            float atten=0;
            for (int j=0;j<5;++j) {
                int X=x+dx[a]*rad[j],Y=y+dy[a]*rad[j];
                if (X<0 || Y<0 || X>=w || Y>=h) continue;
                int t=X+Y*w;
                float dist=depth[t]-depth[k];
                if (j==0 && (owner[t]!=id || fabsf(dist)>5 || fabsf(light[t]-light[k])>.26f)) edge++;
                if (dist<=1.25f*rad[j] || dist>64.f*rad[j]) continue;
                float horizon=dist/(dist+rad[j]);
                atten=fmaxf(atten,horizon*(1.f-.13f*j));
            }
            occ+=atten;
        }
        float L=light[k]*(1-.056f*occ)*(edge?edge>2?.52f:.72f:1.f);
        for (int c=0;c<3;++c) rgb[3*k+c]=(uint8_t)fminf(colors[3*id+c]*L+3.f,255.f);
    }
}
