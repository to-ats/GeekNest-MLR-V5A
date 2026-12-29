#pragma once
#include <stdint.h>

// Values transcribed from the supplied GeekNest V5A schematic/project.
// Confirm against the exact PCB revision before any RF-control implementation.
namespace v5a {
constexpr int I2C_SDA_PIN = 13;
constexpr int I2C_SCL_PIN = 15;
constexpr uint32_t I2C_CLOCK_HZ = 100000;
constexpr uint8_t SI4732_ADDR = 0x11;
constexpr uint8_t SI5351_ADDR = 0x60;
constexpr uint8_t XL9555_ADDR = 0x20;
}
