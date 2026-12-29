#include "basalt/kernels/native_mmvq.hpp"
#include <cuda_runtime.h>
#include <vector>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <algorithm>
using namespace basalt::kernels;
#define CHECK(x) do{cudaError_t e=(x);if(e){printf("%s\n",cudaGetErrorString(e));return 1;}}while(0)
int main(){
 cudaStream_t st;CHECK(cudaStreamCreate(&st));native_mmvq_set_multi_exact(true);
 constexpr int N=248320, X=64*36;
 unsigned char *w,*x;float *y;
 CHECK(cudaMalloc(&w,N*1680));CHECK(cudaMalloc(&x,X*8));CHECK(cudaMalloc(&y,8*N*4));
 std::vector<unsigned char> h(N*1680);unsigned z=19;
 for(auto& a:h){z=z*1664525+1013904223;a=z>>24;}
 for(size_t i=209;i<h.size();i+=210)h[i]=0x24+i%12;
 CHECK(cudaMemcpy(w,h.data(),h.size(),cudaMemcpyHostToDevice));
 for(int i=1;i<X*8;i+=36)h[i]=0x22+i%9;
 CHECK(cudaMemcpy(x,h.data(),X*8,cudaMemcpyHostToDevice));
 std::vector<float> ref(N*8),out(N*8);
 cudaEvent_t a,b;CHECK(cudaEventCreate(&a));CHECK(cudaEventCreate(&b));
 for(int n:{N,N-3}){
 for(int j=0;j<8;j++)native_q6_k_mmvq(w,x+j*X,y+j*n,2048,n,1,st);
 CHECK(cudaMemcpy(ref.data(),y,n*32,cudaMemcpyDeviceToHost));
 for(int k:{7,5,6,8}){
 auto go=[&]{native_q6_k_mmvq(w,x,y,2048,n,k,st);};
 CHECK(cudaMemset(y,0,n*32));go();CHECK(cudaMemcpy(out.data(),y,k*n*4,cudaMemcpyDeviceToHost));
 int bad=0;for(int i=0;i<k*n;i++)bad+=memcmp(&out[i],&ref[i],4)!=0;
 float t[21];for(auto& v:t){CHECK(cudaEventRecord(a,st));go();CHECK(cudaEventRecord(b,st));CHECK(cudaEventSynchronize(b));CHECK(cudaEventElapsedTime(&v,a,b));}
 std::sort(t,t+21);printf("%s %d %d bad=%d %.4f ms\n",getenv("BASALT_Q6_TILE"),n,k,bad,t[10]);if(bad)return 2;
 }}
}