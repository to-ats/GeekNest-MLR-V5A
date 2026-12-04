#pragma once
#include "radio/model.h"
typedef enum { MLR_BANK_BROADCAST = 0, MLR_BANK_AMATEUR = 1, MLR_BANK_COUNT = 2 } mlr_channel_bank_t;
void mlr_channel_bank_turn(int delta);
bool mlr_channel_step(radio_model_t* model, int delta);
const char* mlr_channel_bank_name(void);
const char* mlr_channel_name(void);
