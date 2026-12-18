// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
// numeric-semantics numerical and quantity semantics C++11 evaluator (review only).
//
// C++ implementation of the draft.oaif.d03-numeric-semantics/1
// vector protocol shared with conformance/numeric_semantics_vectors.py,
// conformance/check-numeric-semantics-vectors.mjs and
// tests/native/numeric_semantics_vectors.c. One normative vector set, four
// evaluators authored in one campaign; each vector carries ONE
// specification-derived expectation replicated per language, so agreement is a
// consistency check rather than independent verification. The exact agreement is
// asserted by tests/test_numeric_semantics_vectors.py.
// No normative admission and no IEEE-754 conformance claim beyond what the
// executed vectors prove.
//
// Usage: d03_numeric_vectors_cpp <flattened-vector-file>
//
// Each input line is "<id> <op> <argument>..." (space separated; comment
// lines start with '#'). Each output line is "<id> <STATUS> <value>" where
// <value> is a decimal integer (integer operations), 16 lowercase hex digits
// of the big-endian IEEE 754 binary64 bits (binary64 operations), or "null".
//
// Build: g++ -std=c++11 -Wall -Wextra -Werror -pedantic
//        tests/native/numeric_semantics_vectors.cpp -o d03_numeric_vectors_cpp
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>

namespace {

constexpr std::int64_t kExactLimit = std::int64_t{1} << 53;

bool parse_int32(const std::string &text, std::int32_t &out)
{
    const char *start = text.c_str();
    char *end = nullptr;
    const long long parsed = std::strtoll(start, &end, 10);
    if (end == start || *end != '\0' || parsed < INT32_MIN || parsed > INT32_MAX)
        return false;
    out = static_cast<std::int32_t>(parsed);
    return true;
}

bool parse_int64(const std::string &text, std::int64_t &out)
{
    const char *start = text.c_str();
    char *end = nullptr;
    const long long parsed = std::strtoll(start, &end, 10);
    if (end == start || *end != '\0')
        return false;
    out = static_cast<std::int64_t>(parsed);
    return true;
}

bool mode_known(const std::string &mode)
{
    return mode == "half_away" || mode == "half_even" || mode == "floor" || mode == "ceil";
}

// Round the exact rational p/d (d > 0): floor quotient q, remainder
// 0 <= r < d. Mirrors the Python/JS/C reference rules.
std::int64_t round_exact(std::int64_t p, std::int64_t d, const std::string &mode)
{
    std::int64_t q = p / d;
    std::int64_t r = p % d;
    if (r != 0 && r < 0) {
        q -= 1;
        r = p - q * d; // floor remainder: 0 <= r < d
    }
    if (mode == "floor")
        return q;
    if (mode == "ceil")
        return r == 0 ? q : q + 1;
    const std::int64_t twice = 2 * r;
    if (twice < d)
        return q;
    if (twice > d)
        return q + 1;
    if (mode == "half_even")
        return (q % 2 == 0) ? q : q + 1;
    return p >= 0 ? q + 1 : q; // half_away
}

void print_integer(const std::string &id, const std::string &status,
                   std::int64_t value, bool has_value)
{
    if (has_value)
        std::printf("%s %s %lld\n", id.c_str(), status.c_str(),
                    static_cast<long long>(value));
    else
        std::printf("%s %s null\n", id.c_str(), status.c_str());
}

void print_bits(const std::string &id, double value)
{
    std::uint64_t raw = 0;
    std::memcpy(&raw, &value, sizeof raw); // canonical bits on either endianness
    static const char *kHex = "0123456789abcdef";
    std::string rendered;
    for (int i = 0; i < 8; ++i) {
        const unsigned byte = static_cast<unsigned>((raw >> (56 - 8 * i)) & 0xFFu);
        rendered.push_back(kHex[byte >> 4]);
        rendered.push_back(kHex[byte & 0x0Fu]);
    }
    std::printf("%s OK %s\n", id.c_str(), rendered.c_str());
}

bool evaluate(const std::string &id, const std::string &op,
              const std::vector<std::string> &args)
{
    std::int32_t a = 0;
    std::int32_t b = 0;
    std::int32_t d = 0;
    if (op == "fixed_scale") {
        if (args.size() != 4 || !parse_int32(args[0], a) || !parse_int32(args[1], b) ||
            !parse_int32(args[2], d) || !mode_known(args[3]) || d <= 0) {
            print_integer(id, "INVALID", 0, false);
            return true;
        }
        const std::int64_t result =
            round_exact(static_cast<std::int64_t>(a) * static_cast<std::int64_t>(b),
                        static_cast<std::int64_t>(d), args[3]);
        if (result < INT32_MIN || result > INT32_MAX)
            print_integer(id, "OVERFLOW", 0, false);
        else
            print_integer(id, "OK", result, true);
        return true;
    }
    if (op == "q16_mul") {
        if (args.size() != 2 || !parse_int32(args[0], a) || !parse_int32(args[1], b)) {
            print_integer(id, "INVALID", 0, false);
            return true;
        }
        const std::int64_t result =
            round_exact(static_cast<std::int64_t>(a) * static_cast<std::int64_t>(b),
                        65536, "half_away");
        if (result < INT32_MIN || result > INT32_MAX)
            print_integer(id, "OVERFLOW", 0, false);
        else
            print_integer(id, "OK", result, true);
        return true;
    }
    if (op == "sat_add" || op == "sat_mul") {
        if (args.size() != 2 || !parse_int32(args[0], a) || !parse_int32(args[1], b)) {
            print_integer(id, "INVALID", 0, false);
            return true;
        }
        const std::int64_t total = op == "sat_add"
                                       ? static_cast<std::int64_t>(a) + static_cast<std::int64_t>(b)
                                       : static_cast<std::int64_t>(a) * static_cast<std::int64_t>(b);
        if (total < INT32_MIN)
            print_integer(id, "SATURATED", INT32_MIN, true);
        else if (total > INT32_MAX)
            print_integer(id, "SATURATED", INT32_MAX, true);
        else
            print_integer(id, "OK", total, true);
        return true;
    }
    if (op == "f64_exact") {
        std::int64_t n = 0;
        if (args.size() != 1 || !parse_int64(args[0], n)) {
            print_integer(id, "INVALID", 0, false);
            return true;
        }
        const std::uint64_t magnitude =
            n < 0 ? static_cast<std::uint64_t>(-(n + 1)) + 1u : static_cast<std::uint64_t>(n);
        if (magnitude <= static_cast<std::uint64_t>(kExactLimit))
            print_bits(id, static_cast<double>(n));
        else
            std::printf("%s NOT_EXACT null\n", id.c_str());
        return true;
    }
    if (op == "celsius_to_fahrenheit" || op == "km_to_miles") {
        if (args.size() != 1) {
            print_integer(id, "INVALID", 0, false);
            return true;
        }
        char *end = nullptr;
        const double x = std::strtod(args[0].c_str(), &end); // C99 hexadecimal float form
        if (end == args[0].c_str() || *end != '\0') {
            print_integer(id, "INVALID", 0, false);
            return true;
        }
        if (op == "celsius_to_fahrenheit")
            print_bits(id, x * 9.0 / 5.0 + 32.0);
        else
            // The international mile is exactly 1.609344 km, so kilometres to
            // miles divides by that factor (multiplying converts the other way).
            print_bits(id, x / 1.609344);
        return true;
    }
    return false;
}

} // namespace

int main(int argc, char **argv)
{
    if (argc != 2) {
        std::fprintf(stderr, "usage: d03_numeric_vectors_cpp <flattened-vector-file>\n");
        return 2;
    }
    std::ifstream input(argv[1]);
    if (!input) {
        std::fprintf(stderr, "numeric-semantics: cannot open %s\n", argv[1]);
        return 2;
    }
    std::string line;
    int evaluated = 0;
    while (std::getline(input, line)) {
        std::vector<std::string> fields;
        std::string token;
        std::istringstream stream(line);
        while (stream >> token)
            fields.push_back(token);
        if (fields.empty() || fields[0].front() == '#')
            continue;
        if (fields.size() < 2) {
            std::fprintf(stderr, "numeric-semantics: malformed vector line\n");
            return 2;
        }
        const std::vector<std::string> args(fields.begin() + 2, fields.end());
        if (!evaluate(fields[0], fields[1], args)) {
            std::fprintf(stderr, "numeric-semantics: unsupported vector line: %s %s\n",
                         fields[0].c_str(), fields[1].c_str());
            return 2;
        }
        evaluated += 1;
    }
    std::printf("# numeric-semantics C++ vectors evaluated: %d\n", evaluated);
    return 0;
}
