// SPDX-License-Identifier: MIT
// lsrl_test: compares the resyn2 and the agent version of a netlist running side by side in the
// FPGA (lsrl_axi wrapper, register map in fpga_demo/gen_wrapper.py).
//
//   1) register mode: the ARM core writes random inputs, reads both outputs and compares them
//   2) hardware mode: an LFSR in the FPGA feeds a new input vector every clock cycle and counts
//      the cycles in which the two outputs differ
//
// Build (static, runs on any aarch64 Linux):  aarch64-linux-gnu-gcc -O2 -static -o lsrl_test lsrl_test.c
// Run on the board (root, /dev/mem):          sudo ./lsrl_test [n_vectors] [seconds] [base_hex]
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

#define R_IN      0x00
#define R_OUT_R   0x40
#define R_OUT_A   0x80
#define R_CTRL    0xC0
#define R_STATUS  0xC4
#define R_TESTS   0xC8
#define R_MISM    0xD0
#define R_NIN     0xD4
#define R_NOUT    0xD8
#define R_MAGIC   0xFC

static volatile uint32_t *regs;
static inline uint32_t rd(unsigned off) { return regs[off / 4]; }
static inline void wr(unsigned off, uint32_t v) { regs[off / 4] = v; }

static uint64_t rng = 0x9E3779B97F4A7C15ull;
static uint32_t xr(void) { rng ^= rng << 13; rng ^= rng >> 7; rng ^= rng << 17; return (uint32_t)rng; }

static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec * 1e-9; }

int main(int argc, char **argv) {
    long n = argc > 1 ? atol(argv[1]) : 100000;
    int secs = argc > 2 ? atoi(argv[2]) : 5;
    off_t base = argc > 3 ? (off_t)strtoull(argv[3], NULL, 16) : (off_t)0xA0000000;

    int fd = open("/dev/mem", O_RDWR | O_SYNC);
    if (fd < 0) { perror("/dev/mem (sudo ile calistirin)"); return 1; }
    regs = mmap(NULL, 0x1000, PROT_READ | PROT_WRITE, MAP_SHARED, fd, base);
    if (regs == MAP_FAILED) { perror("mmap"); return 1; }

    uint32_t magic = rd(R_MAGIC);
    if (magic != 0x4C53524C) {
        printf("HATA: 0x%08llx adresinde lsrl_axi bulunamadi (MAGIC=0x%08x). Bitstream yuklendi mi?\n",
               (unsigned long long)base, magic);
        return 1;
    }
    unsigned n_in = rd(R_NIN), n_out = rd(R_NOUT);
    unsigned wi = (n_in + 31) / 32, wo = (n_out + 31) / 32;
    printf("lsrl_axi bulundu @0x%08llx: %u giris, %u cikis\n", (unsigned long long)base, n_in, n_out);
    printf("Ayni girisler iki devreye birden veriliyor: u_resyn2 (resyn2) ve u_agent (DDQL recetesi)\n\n");

    // ---------------------------------------------------------------- 1) register mode
    wr(R_CTRL, 0);
    long same = 0, diff = 0;
    double t0 = now();
    for (long i = 0; i < n; i++) {
        uint32_t in[16], a[16], b[16];
        for (unsigned k = 0; k < wi; k++) { in[k] = xr(); wr(R_IN + 4 * k, in[k]); }
        int eq = 1;
        for (unsigned k = 0; k < wo; k++) { a[k] = rd(R_OUT_R + 4 * k); b[k] = rd(R_OUT_A + 4 * k); if (a[k] != b[k]) eq = 0; }
        eq ? same++ : diff++;
        if (i < 3) {
            printf("ornek %ld  giris  =", i + 1);
            for (int k = wi - 1; k >= 0; k--) printf(" %08x", in[k]);
            printf("\n          resyn2 =");
            for (int k = wo - 1; k >= 0; k--) printf(" %08x", a[k]);
            printf("\n          ajan   =");
            for (int k = wo - 1; k >= 0; k--) printf(" %08x", b[k]);
            printf("   %s\n", eq ? "AYNI" : "FARKLI");
        }
    }
    printf("\n[1] Yazilimdan test : %ld rastgele giris, %ld ayni, %ld farkli  (%.2f s)\n", n, same, diff, now() - t0);

    // ---------------------------------------------------------------- 2) hardware LFSR mode
    wr(R_CTRL, 2);                 // clear counters
    wr(R_CTRL, 1);                 // run
    sleep(secs);
    wr(R_CTRL, 0);
    uint64_t tests = rd(R_TESTS) | ((uint64_t)rd(R_TESTS + 4) << 32);
    uint32_t mism = rd(R_MISM);
    printf("[2] Donanim testi   : %d saniyede %llu giris vektoru (saniyede ~%.0f milyon), %u farkli\n",
           secs, (unsigned long long)tests, tests / (secs * 1e6), mism);

    int ok = diff == 0 && mism == 0 && tests > 0;
    printf("\nSONUC: %s\n", ok ? "iki devre butun testlerde ayni ciktiyi verdi" : "FARK BULUNDU");
    munmap((void *)regs, 0x1000);
    close(fd);
    return ok ? 0 : 2;
}
