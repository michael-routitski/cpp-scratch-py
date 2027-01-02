#include <bitset>
#include <cstdint>
#include <iostream>

int main() {
    uint64_t a = 0b@a@ULL;
    uint64_t b = 0b@b@ULL;
    uint64_t c = 0b@c@ULL;
    uint64_t d = 0b@d@ULL;
    uint64_t r = 0b@r@ULL;

    @EXPRESSION@

    std::cout << "a:" << std::bitset<64>(a) << '\n'
              << "b:" << std::bitset<64>(b) << '\n'
              << "c:" << std::bitset<64>(c) << '\n'
              << "d:" << std::bitset<64>(d) << '\n'
              << "r:" << std::bitset<64>(r) << '\n';
    return 0;
}
