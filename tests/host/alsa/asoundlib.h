/* SPDX-License-Identifier: GPL-2.0-or-later
 * The few ALSA declarations src/platform.c uses, for the host build (tests/host/run.sh) on a
 * machine without the ALSA headers; alsa_fake.c stands in for libasound. */
#ifndef Q2_FAKE_ALSA_H
#define Q2_FAKE_ALSA_H
#include <sys/types.h>
typedef struct snd_pcm snd_pcm_t;
typedef long snd_pcm_sframes_t;
typedef unsigned long snd_pcm_uframes_t;
enum { SND_PCM_STREAM_PLAYBACK = 0 };
enum { SND_PCM_FORMAT_S16_LE = 2 };
enum { SND_PCM_ACCESS_RW_INTERLEAVED = 3 };
#define SND_PCM_NONBLOCK 1
int snd_pcm_open(snd_pcm_t **pcm, const char *name, int stream, int mode);
int snd_pcm_set_params(snd_pcm_t *pcm, int format, int access, unsigned channels, unsigned rate,
                       int soft_resample, unsigned latency);
int snd_pcm_close(snd_pcm_t *pcm);
int snd_pcm_drop(snd_pcm_t *pcm);
int snd_pcm_prepare(snd_pcm_t *pcm);
int snd_pcm_recover(snd_pcm_t *pcm, int err, int silent);
int snd_pcm_delay(snd_pcm_t *pcm, snd_pcm_sframes_t *delay);
snd_pcm_sframes_t snd_pcm_writei(snd_pcm_t *pcm, const void *buffer, snd_pcm_uframes_t size);
#endif
