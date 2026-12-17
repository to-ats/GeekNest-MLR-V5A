#include "app/mlr_channel_banks.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

int main(void) {
  static const uint32_t expected_hz[] = {
    1840000, 3700000, 5357000, 7100000, 10130000,
    14200000, 18100000, 21200000, 24940000, 28400000
  };
  static const char* expected_names[] = {
    "160m 1840 LSB", "80m 3700 LSB", "60m 5357 USB",
    "40m 7100 LSB", "30m 10130 USB", "20m 14200 USB",
    "17m 18100 USB", "15m 21200 USB", "12m 24940 USB",
    "10m 28400 USB"
  };
  radio_model_t model;
  radio_model_init(&model);
  mlr_channel_bank_turn(1);
  assert(strcmp(mlr_channel_bank_name(), "Radioamatori") == 0);
  for (size_t i = 0; i < sizeof expected_hz / sizeof expected_hz[0]; ++i) {
    assert(mlr_channel_step(&model, i == 0 ? 0 : 1));
    assert(radio_model_band(&model)->min_hz <= radio_model_frequency(&model));
    assert(radio_model_frequency(&model) == expected_hz[i]);
    assert(strcmp(mlr_channel_name(), expected_names[i]) == 0);
  }
  assert(mlr_channel_step(&model, 1));
  assert(radio_model_frequency(&model) == expected_hz[0]);
  assert(mlr_channel_step(&model, 3));
  assert(radio_model_frequency(&model) == expected_hz[3]);
  assert(mlr_channel_step(&model, -2));
  assert(radio_model_frequency(&model) == expected_hz[1]);

  mlr_channel_bank_turn(1);
  assert(strcmp(mlr_channel_bank_name(), "Broadcasting") == 0);
  assert(mlr_channel_step(&model, 0));
  assert(radio_model_frequency(&model) == 999000);
  assert(mlr_channel_step(&model, 3));
  assert(radio_model_frequency(&model) == 6075000);
  puts("Quick memories: broadcast and amateur banks, multi-detent wrap passed");
  return 0;
}
