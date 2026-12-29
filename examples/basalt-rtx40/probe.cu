#include "basalt/kernels/native_mmvq.hpp"
#include "basalt/kernels/window_gemm.hpp"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cuda_runtime.h>
#include <random>
#include <vector>
using namespace basalt::kernels;
#define OK(x)                                                                  \
  do {                                                                         \
    auto e = (x);                                                              \
    if (e != cudaSuccess) {                                                    \
      printf("error line %d %s\n", __LINE__, cudaGetErrorString(e));           \
      return 1;                                                                \
    }                                                                          \
  } while (0)
int main() {
  constexpr int N = 2048, M = 8 * N;
  float *x, *w, *tmp;
  unsigned char *a, *b, *p, *q;
  cudaStream_t s;
  OK(cudaStreamCreate(&s));
  OK(cudaMalloc(&x, 4 * M));
  OK(cudaMalloc(&w, 4 * N));
  OK(cudaMalloc(&tmp, 4 * M));
  for (auto v : {&a, &b, &p, &q}) {
    OK(cudaMalloc(v, 2 * M));
    OK(cudaMemset(*v, 99, 2 * M));
  }
  std::mt19937 rng(823);
  std::normal_distribution<float> g;
  std::vector<float> h(M), weights(N);
  std::vector<unsigned char> u(2 * M), v(2 * M);
  for (int round = 0; round < 12; round++) {
    for (auto &z : h)
      z = round == 0 ? 0 : g(rng) * std::exp2(float(round - 5));
    for (auto &z : weights)
      z = g(rng);
    OK(cudaMemcpy(x, h.data(), 4 * M, cudaMemcpyHostToDevice));
    OK(cudaMemcpy(w, weights.data(), 4 * N, cudaMemcpyHostToDevice));
    for (int t = 1; t <= 8; t++)
      for (int skip = 0; skip <= 1 && skip < t; skip++) {
        auto op = [&](int f) {
          if (f)
            wgemm::norm_q81_2048(x, w, 1e-6f, t, b, q, s, skip);
          else {
            wgemm::norm_pack(x, w, 1e-6f, N, t, a, tmp, s);
            native_quantize_q8_1(tmp + skip * N, p, N, t - skip, s);
          }
        };
        op(0);
        op(1);
        OK(cudaStreamSynchronize(s));
        for (int f : {0, 1}) {
          int n = f ? (t - skip) * N / 32 * 36 : t * N * 2;
          OK(cudaMemcpy(u.data(), f ? p : a, n, cudaMemcpyDeviceToHost));
          OK(cudaMemcpy(v.data(), f ? q : b, n, cudaMemcpyDeviceToHost));
          if (!std::equal(u.begin(), u.begin() + n, v.begin())) {
            printf("mismatch round=%d rows=%d skip=%d q=%d\n", round, t, skip,
                   f);
            return 2;
          }
        }
        if (round == 11 && t - skip == 7) {
          cudaGraphExec_t exe[2];
          cudaGraph_t graph[2];
          for (int i : {0, 1}) {
            OK(cudaStreamBeginCapture(s, cudaStreamCaptureModeThreadLocal));
            for (int j = 0; j < 50; j++)
              op(i);
            OK(cudaStreamEndCapture(s, &graph[i]));
            OK(cudaGraphInstantiate(&exe[i], graph[i], 0));
          }
          cudaEvent_t st, en;
          OK(cudaEventCreate(&st));
          OK(cudaEventCreate(&en));
          for (int k = 0; k < 8; k++)
            for (int j = 0; j < 2; j++) {
              int i = j ^ (k % 2);
              OK(cudaGraphLaunch(exe[i], s));
              OK(cudaEventRecord(st, s));
              for (int z = 0; z < 100; z++)
                OK(cudaGraphLaunch(exe[i], s));
              OK(cudaEventRecord(en, s));
              OK(cudaEventSynchronize(en));
              float ms;
              OK(cudaEventElapsedTime(&ms, st, en));
              printf("skip=%d fused=%d us=%.4f\n", skip, i, ms / 5);
            }
        }
      }
  }
  puts("180 comparisons passed");
}
