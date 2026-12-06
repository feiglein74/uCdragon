/*
 * beep – Töne auf dem Piezo des uCdragon (PA26, Jumper BEEP_EN) per GPIO-Bit-Banging über /dev/mem.
 * TC0/TIOA0 ist vom Linux-Systemtimer belegt, daher Software-Rechteck mit genauem Timing.
 * Verwendung: beep <freq_hz>:<dauer_ms> [...]      (freq 0 = Pause)
 * Beispiel:   beep 523:300 587:300 659:300 698:300 784:300 880:300 988:300 1047:600
 */
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

#define PIO_PAGE 0xFFFFF000u
#define PIOA     0x400u          /* PIOA bei 0xFFFFF400 */
#define PIO_PER  0x00
#define PIO_OER  0x10
#define PIO_ODR  0x14
#define PIO_OSR  0x18
#define PIO_PSR  0x08
#define PIO_SODR 0x30
#define PIO_CODR 0x34
#define PIN      (1u << 26)      /* PA26 */

static volatile uint32_t *pio;
#define REG(off) pio[(PIOA + (off)) / 4]

static uint64_t now_ns(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000ull + t.tv_nsec;
}

static void tone(unsigned freq, unsigned ms)
{
    uint64_t end = now_ns() + (uint64_t)ms * 1000000ull;
    if (freq == 0) {                       /* Pause */
        while (now_ns() < end) ;
        return;
    }
    uint64_t half = 500000000ull / freq, next = now_ns();
    int level = 0;
    while (next < end) {
        next += half;
        while (now_ns() < next) ;
        if ((level ^= 1)) REG(PIO_SODR) = PIN; else REG(PIO_CODR) = PIN;
    }
    REG(PIO_CODR) = PIN;
}

int main(int argc, char **argv)
{
    if (argc < 2) {
        fprintf(stderr, "Verwendung: %s <freq_hz>:<dauer_ms> ...\n", argv[0]);
        return 1;
    }
    int fd = open("/dev/mem", O_RDWR | O_SYNC);
    if (fd < 0) { perror("/dev/mem"); return 1; }
    pio = mmap(NULL, 0x1000, PROT_READ | PROT_WRITE, MAP_SHARED, fd, PIO_PAGE);
    if (pio == MAP_FAILED) { perror("mmap"); return 1; }

    if (!(REG(PIO_PSR) & PIN) || (REG(PIO_OSR) & PIN)) {
        fprintf(stderr, "PA26 ist nicht als freier GPIO-Eingang konfiguriert – Abbruch\n");
        return 1;
    }
    REG(PIO_CODR) = PIN;
    REG(PIO_OER)  = PIN;
    for (int i = 1; i < argc; i++) {
        unsigned f, d;
        if (sscanf(argv[i], "%u:%u", &f, &d) == 2) tone(f, d);
    }
    REG(PIO_ODR) = PIN;                    /* wieder Eingang */
    return 0;
}
