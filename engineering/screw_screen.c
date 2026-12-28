/* Independent surface-vs-finite-cylinder screen. Clip triangles at the two
   end planes, then find radial distance from origin to projected polygon.
   This detects penetration of the boundary mesh, not solid containment.
   Inputs in mm. Face indices zero-based within each solid. */
#include <math.h>
#include <stdint.h>
#ifdef _WIN32
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#endif
typedef struct {double x,y,z;} Point;
static int clip(const Point *p,int n,Point *out,double level,double sign) {
    int count=0;
    for (int i=0;i<n;i++) {
        Point a=p[i],b=p[(i+1)%n];
        double ad=sign*(a.z-level),bd=sign*(b.z-level);
        if(ad>=0)out[count++]=a;
        if((ad<0)!=(bd<0)) {
            double t=ad/(ad-bd);
            out[count++]=(Point){a.x+(b.x-a.x)*t,a.y+(b.y-a.y)*t,level};
        }
    }
    return count;
}
static double radial(const Point *p,int n) {
    int pos=0,neg=0;
    double best=1e24,area=0.;
    for(int i=0;i<n;i++) {
        Point a=p[i],b=p[(i+1)%n];
        double dx=b.x-a.x,dy=b.y-a.y;
        double cross=a.x*b.y-a.y*b.x;
        area+=cross;
        pos|=(cross>1e-11);neg|=(cross< -1e-11);
        double den=dx*dx+dy*dy;
        double alpha=den>1e-25?-(dx*a.x+dy*a.y)/den:0.;
        if(alpha<0.)alpha=0.;
        if(alpha>1.)alpha=1.;
        double x=a.x+alpha*dx,y=a.y+alpha*dy;
        double s=x*x+y*y;
        if(s<best)best=s;
    }
    if(fabs(area)>1e-10&&!(pos&&neg))return 0.;
    return best;
}
EXPORT double nearest(const float *v,const int32_t *id,int nf,const double *T,double length) {
    double result=1.e24;
    for(int i=0;i<nf;i++) {
        Point a[10],b[10];int above=0,below=0;
        for(int j=0;j<3;j++){
            const float *p=v+3*id[i*3+j];
            double z=T[8]*p[0]+T[9]*p[1]+T[10]*p[2]+T[11];
            a[j].z=z;above+=z>length;below+=z<0.;
        }
        if(above==3||below==3)continue;
        for(int j=0;j<3;j++){
            const float *p=v+3*id[i*3+j];
            a[j].x=T[0]*p[0]+T[1]*p[1]+T[2]*p[2]+T[3];
            a[j].y=T[4]*p[0]+T[5]*p[1]+T[6]*p[2]+T[7];
        }
        int n=clip(a,3,b,0.,1.);
        n=clip(b,n,a,length,-1.);
        if(!n)continue;
        double value=radial(a,n);
        if(value<result)result=value;
        if(result<1.e-18)return 0.;
    }
    return sqrt(result);
}
