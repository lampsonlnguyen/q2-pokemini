/* SPDX-License-Identifier: GPL-2.0-or-later
 * A sound card for the host build: it plays at the set rate in real time (so the player's pacing
 * by the sound is exercised), holds 100 ms, and with ALSA_DUMP=file writes what it played there
 * as raw S16LE stereo. */
#include <alsa/asoundlib.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

struct snd_pcm { unsigned rate; double start; unsigned long long played; FILE *dump; };
static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec / 1e9;
}
int snd_pcm_open(snd_pcm_t **pcm, const char *name, int stream, int mode) {
    (void)name; (void)stream; (void)mode;
    *pcm = calloc(1, sizeof **pcm);
    const char *dump = getenv("ALSA_DUMP");
    if (dump) (*pcm)->dump = fopen(dump, "wb");
    return *pcm ? 0 : -1;
}
int snd_pcm_set_params(snd_pcm_t *pcm, int format, int access, unsigned channels, unsigned rate,
                       int soft_resample, unsigned latency) {
    (void)format; (void)access; (void)channels; (void)soft_resample; (void)latency;
    pcm->rate = rate, pcm->start = now(), pcm->played = 0;
    return 0;
}
static long queued(snd_pcm_t *pcm) {
    long consumed = (long)((now() - pcm->start) * pcm->rate);
    long q = (long)pcm->played - consumed;
    if (q < 0) { pcm->start = now(); pcm->played = 0; q = 0; }   /* an underrun: starts over */
    return q;
}
snd_pcm_sframes_t snd_pcm_writei(snd_pcm_t *pcm, const void *buffer, snd_pcm_uframes_t size) {
    long room = pcm->rate / 10 - queued(pcm);
    if (room <= 0) return -11; /* -EAGAIN */
    if ((long)size > room) size = room;
    if (pcm->dump) fwrite(buffer, 4, size, pcm->dump);
    pcm->played += size;
    return (snd_pcm_sframes_t)size;
}
int snd_pcm_delay(snd_pcm_t *pcm, snd_pcm_sframes_t *delay) { *delay = queued(pcm); return 0; }
int snd_pcm_close(snd_pcm_t *pcm) { if (pcm->dump) fclose(pcm->dump); free(pcm); return 0; }
int snd_pcm_drop(snd_pcm_t *pcm) { pcm->start = now(), pcm->played = 0; return 0; }
int snd_pcm_prepare(snd_pcm_t *pcm) { (void)pcm; return 0; }
int snd_pcm_recover(snd_pcm_t *pcm, int err, int silent) { (void)pcm; (void)err; (void)silent; return 0; }
