#include <bitset>
#include <cstdint>
#include <iostream>

int main() {
    uint64_t a = 0b@a@ULL;
    uint64_t b = 0b@b@ULL;
    uint64_t c = 0b@c@ULL;
    uint64_t d = 0b@d@ULL;
    uint64_t e = 0b@e@ULL;
    uint64_t f = 0b@f@ULL;
    uint64_t g = 0b@g@ULL;
    uint64_t h = 0b@h@ULL;
    uint64_t r = 0b@r@ULL;

    @EXPRESSION@

    std::cout << "a:" << std::bitset<64>(a) << '\n'
              << "b:" << std::bitset<64>(b) << '\n'
              << "c:" << std::bitset<64>(c) << '\n'
              << "d:" << std::bitset<64>(d) << '\n'
              << "e:" << std::bitset<64>(e) << '\n'
              << "f:" << std::bitset<64>(f) << '\n'
              << "g:" << std::bitset<64>(g) << '\n'
              << "h:" << std::bitset<64>(h) << '\n'
              << "r:" << std::bitset<64>(r) << '\n';
    return 0;
}
