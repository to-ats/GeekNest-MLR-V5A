#include "mlr_channel_banks.h"
#include "drivers/si473x/settings.h"
#include <stddef.h>

typedef struct {
  mlr_channel_bank_t bank;
  size_t band;
  uint32_t hz;
  si473x_mode_t mode;
  const char* name;
} mlr_channel_t;

/* Frequencies are nominal channel centres, not guarantees of local activity.
   Only bands and modes already supported by the V5A baseline are listed. */
static const mlr_channel_t channels[] = {
  {MLR_BANK_BROADCAST, 1,  999000, SI473X_AM, "MW 999 kHz"},
  {MLR_BANK_BROADCAST, 1, 1008000, SI473X_AM, "MW 1008 kHz"},
  {MLR_BANK_BROADCAST, 1, 1440000, SI473X_AM, "MW 1440 kHz"},
  {MLR_BANK_BROADCAST, 2,  6075000, SI473X_AM, "SW 6075 kHz"},
  {MLR_BANK_BROADCAST, 2,  6155000, SI473X_AM, "SW 6155 kHz"},
  {MLR_BANK_BROADCAST, 2,  7200000, SI473X_AM, "SW 7200 kHz"},
  {MLR_BANK_BROADCAST, 2,  9410000, SI473X_AM, "SW 9410 kHz"},
  {MLR_BANK_BROADCAST, 2, 11790000, SI473X_AM, "SW 11790 kHz"},
  {MLR_BANK_BROADCAST, 2, 15120000, SI473X_AM, "SW 15120 kHz"},
  /* ITU Region 1 amateur-band quick memories; free tuning remains continuous in SW. */
  {MLR_BANK_AMATEUR, 2,  1840000, SI473X_LSB, "160m 1840 LSB"},
  {MLR_BANK_AMATEUR, 2,  3700000, SI473X_LSB, "80m 3700 LSB"},
  {MLR_BANK_AMATEUR, 2,  5357000, SI473X_USB, "60m 5357 USB"},
  {MLR_BANK_AMATEUR, 2,  7100000, SI473X_LSB, "40m 7100 LSB"},
  {MLR_BANK_AMATEUR, 2, 10130000, SI473X_USB, "30m 10130 USB"},
  {MLR_BANK_AMATEUR, 2, 14200000, SI473X_USB, "20m 14200 USB"},
  {MLR_BANK_AMATEUR, 2, 18100000, SI473X_USB, "17m 18100 USB"},
  {MLR_BANK_AMATEUR, 2, 21200000, SI473X_USB, "15m 21200 USB"},
  {MLR_BANK_AMATEUR, 2, 24940000, SI473X_USB, "12m 24940 USB"},
  {MLR_BANK_AMATEUR, 2, 28400000, SI473X_USB, "10m 28400 USB"},
};
static mlr_channel_bank_t active_bank = MLR_BANK_BROADCAST;
static size_t active_channel = 0;
static int wrap(int value, int count) { return (value % count + count) % count; }

const char* mlr_channel_bank_name(void) {
  return active_bank == MLR_BANK_AMATEUR ? "Radioamatori" : "Broadcasting";
}
const char* mlr_channel_name(void) {
  return channels[active_channel].name;
}
static bool apply(radio_model_t* model, size_t index) {
  const mlr_channel_t* channel = &channels[index];
  if (!radio_model_set_band(model, channel->band)) return false;
  if (!radio_model_set_mode(model, channel->mode)) return false;
  if (!radio_model_set_frequency(model, channel->hz)) return false;
  active_channel = index;
  return true;
}
bool mlr_channel_step(radio_model_t* model, int delta) {
  int count = 0;
  for (size_t i = 0; i < sizeof channels / sizeof channels[0]; ++i)
    if (channels[i].bank == active_bank) ++count;
  if (!count) return false;
  if (delta == 0) return apply(model, active_channel);
  int position = 0;
  for (size_t i = 0; i < sizeof channels / sizeof channels[0]; ++i) {
    if (channels[i].bank == active_bank && i == active_channel) break;
    if (channels[i].bank == active_bank) ++position;
  }
  for (int attempt = 0; attempt < count; ++attempt) {
    position = wrap(position + (delta < 0 ? -1 : 1), count);
    int seen = 0;
    for (size_t i = 0; i < sizeof channels / sizeof channels[0]; ++i) {
      if (channels[i].bank != active_bank) continue;
      if (seen++ == position) return apply(model, i);
    }
  }
  return false;
}
void mlr_channel_bank_turn(int delta) {
  active_bank = (mlr_channel_bank_t)wrap((int)active_bank + (delta < 0 ? -1 : 1), MLR_BANK_COUNT);
  for (size_t i = 0; i < sizeof channels / sizeof channels[0]; ++i) {
    if (channels[i].bank == active_bank) { active_channel = i; return; }
  }
}
