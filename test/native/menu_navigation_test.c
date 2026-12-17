#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include "app/mlr_menu_navigation.h"

int main(void) {
  assert(mlr_menu_next(0, 1, 9) == 1);
  assert(mlr_menu_next(8, 1, 9) == 0);
  assert(mlr_menu_next(0, -1, 9) == 8);
  assert(mlr_menu_next(2, 4, 9) == 6);
  assert(mlr_menu_next(7, -3, 9) == 4);
  assert(mlr_menu_next(3, 0, 9) == 3);
  assert(mlr_menu_next(5, 100, 9) == 6);
  assert(mlr_menu_next(5, -100, 9) == 4);
  assert(mlr_menu_next(5, 1, 0) == 5);
  puts("Encoder menu navigation: forward/reverse/multi-detent/wrap passed");
  return 0;
}
