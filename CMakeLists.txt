# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
cmake_minimum_required(VERSION 3.20)
# Single authoritative product-version declaration for OAIF. Every other product
# version in this repository DERIVES from this line (cmake/OAIFReviewConfig.cmake.in
# substitutes it at the configure_package_config_file call on line 57) or is
# VALIDATED against it by tests/test_semantic_release_scope.py::
# test_single_product_version_authority.
# Do not add a second hand-numbered product version site.
# Two other 1.0.0-valued strings in this tree are NOT this version and must never
# be renumbered with it: the review candidate identity 0.1.0-candidate.1
# (candidates/0.1.0-candidate.1/, an immutable artifact name recorded in dated
# registers) and the oaif/1.0.0 specification contract revision
# (idl/draft-observation-envelope-v1.json "revision", blob-pinned by
# governance/semantic-release-scope-review.json). Declaring the interface library
# version does not authorize publication; see governance/production-qualification.md.
project(OAIFReview VERSION 1.0.0 LANGUAGES C)
include(GNUInstallDirs)
include(CMakePackageConfigHelpers)
include(CheckLanguage)

# Local review build only. No production binary ABI or license assertion.
# Nothing here asserts a supported platform, a measured toolchain or a
# qualification result: the review build is exercised on the CI runners named in
# .github/workflows/standalone-review.yml and no other host is claimed.
add_library(oaif_review_numeric STATIC bindings/c/review_numeric.c)
add_library(OAIFReview::numeric ALIAS oaif_review_numeric)
set_target_properties(oaif_review_numeric PROPERTIES
    EXPORT_NAME numeric C_STANDARD 11 C_STANDARD_REQUIRED YES C_EXTENSIONS NO)
target_include_directories(oaif_review_numeric PUBLIC
    $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/api>
    $<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}>)
# Reuse the isolated counter review implementation without changing its API.
add_library(oaif_counter_review STATIC sdk/review-counter/counter_review.c)
add_library(OAIFReview::counter ALIAS oaif_counter_review)
set_target_properties(oaif_counter_review PROPERTIES
    EXPORT_NAME counter C_STANDARD 11 C_STANDARD_REQUIRED YES C_EXTENSIONS NO)
target_include_directories(oaif_counter_review PUBLIC
    $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/sdk/review-counter/include>
    $<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}>)
# model-metadata: generated review model metadata library for the non-envelope IDLs.
# EXPORT_NAME is the public package component name: consumers write
# find_package(OAIFReview CONFIG REQUIRED COMPONENTS model_metadata) and resolve
# OAIFReview::model_metadata. The retired campaign codename
# "d07_model_metadata" is not a component and no alias is published for it:
# docs/codename-rename-map.md section 6 item 1 lists the EXPORT_NAME among the
# non-path renames, executed under scope decision A of
# governance/codename-cutover-decision-2026-12-18.json.
# tests/test_model_metadata_bindings_semantics.py::D07CMakeSurfaceTests asserts this
# EXPORT_NAME list equals the component list in cmake/OAIFReviewConfig.cmake.in so
# the two cannot drift, on hosts with no CMake installed as well.
add_library(oaif_model_metadata STATIC bindings/c/model_metadata.c)
add_library(OAIFReview::model_metadata ALIAS oaif_model_metadata)
set_target_properties(oaif_model_metadata PROPERTIES
    EXPORT_NAME model_metadata C_STANDARD 11 C_STANDARD_REQUIRED YES C_EXTENSIONS NO)
target_include_directories(oaif_model_metadata PUBLIC
    $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/bindings/c/include>
    $<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}>)
install(TARGETS oaif_review_numeric oaif_counter_review oaif_model_metadata
        EXPORT OAIFReviewTargets
        ARCHIVE DESTINATION "${CMAKE_INSTALL_LIBDIR}")
install(FILES api/oaif/review_numeric.h api/oaif/generated_envelope_metadata.h
        DESTINATION "${CMAKE_INSTALL_INCLUDEDIR}/oaif")
install(FILES sdk/review-counter/include/oaif/counter_review.h
              sdk/review-counter/include/oaif/counter_metadata.h
        DESTINATION "${CMAKE_INSTALL_INCLUDEDIR}/oaif")
install(FILES bindings/c/include/oaif/model_metadata/model_metadata.h
        DESTINATION "${CMAKE_INSTALL_INCLUDEDIR}/oaif/model_metadata")
install(EXPORT OAIFReviewTargets NAMESPACE OAIFReview::
        DESTINATION "${CMAKE_INSTALL_LIBDIR}/cmake/OAIFReview")
configure_package_config_file(cmake/OAIFReviewConfig.cmake.in
    "${CMAKE_CURRENT_BINARY_DIR}/OAIFReviewConfig.cmake"
    INSTALL_DESTINATION "${CMAKE_INSTALL_LIBDIR}/cmake/OAIFReview")
install(FILES "${CMAKE_CURRENT_BINARY_DIR}/OAIFReviewConfig.cmake"
        DESTINATION "${CMAKE_INSTALL_LIBDIR}/cmake/OAIFReview")
# ---------------------------------------------------------------------------
# Native review test surface.
#
# Every native program the review tree compiles is registered here so a
# single `ctest` run covers the whole C/C++ surface instead of one target.
# The Python-side gates (tests/test_numeric_semantics_vectors.py,
# tests/test_model_metadata_bindings_semantics.py and conformance/) stay the
# authority for cross-language outcome AGREEMENT; the CTest registrations below
# add build coverage and an executable smoke assertion for the same programs,
# they replace no gate.
# ---------------------------------------------------------------------------
enable_testing()

# model-metadata native semantic-consistency test for the generated metadata binding.
add_executable(model_metadata_test tests/native/model_metadata.c)
set_target_properties(model_metadata_test PROPERTIES
    C_STANDARD 11 C_STANDARD_REQUIRED YES C_EXTENSIONS NO)
target_link_libraries(model_metadata_test PRIVATE oaif_model_metadata)
# With --scales the program dumps "<unit-id> <numerator> <denominator>" decimal
# strings for tests/test_model_metadata_bindings_semantics.py to compare against
# the Python and JavaScript bindings. Both modes must exit zero.
add_test(NAME model_metadata_test COMMAND model_metadata_test)
add_test(NAME model_metadata_scales COMMAND model_metadata_test --scales)

# The numeric review example is the CLI the conformance differential harness
# drives. Registered as a target so the review build compiles it, and as tests
# that pin the documented refusal behaviour: a refused call leaves *destination
# untouched (api/oaif/review_numeric.h), which is what the sentinel 123456789
# below proves.
add_executable(numeric_review_example examples/native/numeric_review.c)
set_target_properties(numeric_review_example PROPERTIES
    C_STANDARD 11 C_STANDARD_REQUIRED YES C_EXTENSIONS NO)
target_link_libraries(numeric_review_example PRIVATE oaif_review_numeric)
add_test(NAME numeric_review_ok_scale COMMAND numeric_review_example scale 1 1 2)
set_tests_properties(numeric_review_ok_scale PROPERTIES
    PASS_REGULAR_EXPRESSION "OK 1")
add_test(NAME numeric_review_refused_denominator
         COMMAND numeric_review_example scale 1 1 0)
set_tests_properties(numeric_review_refused_denominator PROPERTIES
    PASS_REGULAR_EXPRESSION "INVALID 123456789")
add_test(NAME numeric_review_refused_q16_overflow
         COMMAND numeric_review_example q16 2147483647 131072)
set_tests_properties(numeric_review_refused_q16_overflow PROPERTIES
    PASS_REGULAR_EXPRESSION "OVERFLOW 123456789")
add_test(NAME numeric_review_refused_binary32_nonfinite
         COMMAND numeric_review_example binary32 2139095040)
set_tests_properties(numeric_review_refused_binary32_nonfinite PROPERTIES
    PASS_REGULAR_EXPRESSION "INVALID 123456789")

# numeric-semantics vector evaluators. The C and C++ programs consume a
# flattened "<id> <op> <argument>..." file, the same form the Python gate feeds
# them. It is produced here, at configure time, from the pinned
# test-vectors/d03-*.json families using CMake's own JSON reader, so the CTest
# surface needs no interpreter or package manager beyond CMake itself.
file(GLOB OAIF_NUMERIC_VECTOR_FILES CONFIGURE_DEPENDS
     "${CMAKE_CURRENT_SOURCE_DIR}/test-vectors/d03-*.json")
list(SORT OAIF_NUMERIC_VECTOR_FILES)
if(NOT OAIF_NUMERIC_VECTOR_FILES)
    message(FATAL_ERROR
        "no test-vectors/d03-*.json files found; the native numeric-semantics "
        "CTest surface cannot be registered")
endif()
set(OAIF_NUMERIC_VECTOR_LINES "")
set(OAIF_NUMERIC_VECTOR_COUNT 0)
foreach(vector_file IN LISTS OAIF_NUMERIC_VECTOR_FILES)
    file(READ "${vector_file}" vector_json)
    string(JSON vector_count ERROR_VARIABLE vector_error LENGTH "${vector_json}" vectors)
    if(vector_error OR vector_count LESS 1)
        message(FATAL_ERROR "${vector_file}: no vectors array (${vector_error})")
    endif()
    math(EXPR vector_last "${vector_count} - 1")
    foreach(vector_index RANGE 0 "${vector_last}")
        string(JSON vector_id ERROR_VARIABLE vector_error
               GET "${vector_json}" vectors "${vector_index}" id)
        string(JSON vector_op GET "${vector_json}" vectors "${vector_index}" op)
        string(JSON argument_count LENGTH "${vector_json}" vectors "${vector_index}" args)
        set(argument_text "")
        if(argument_count GREATER 0)
            math(EXPR argument_last "${argument_count} - 1")
            foreach(argument_index RANGE 0 "${argument_last}")
                string(JSON argument GET "${vector_json}" vectors "${vector_index}"
                       args "${argument_index}")
                string(APPEND argument_text " ${argument}")
            endforeach()
        endif()
        string(APPEND OAIF_NUMERIC_VECTOR_LINES "${vector_id} ${vector_op}${argument_text}\n")
        math(EXPR OAIF_NUMERIC_VECTOR_COUNT "${OAIF_NUMERIC_VECTOR_COUNT} + 1")
    endforeach()
endforeach()
set(OAIF_NUMERIC_VECTOR_FILE
    "${CMAKE_CURRENT_BINARY_DIR}/numeric-semantics-vectors.flattened.txt")
file(GENERATE OUTPUT "${OAIF_NUMERIC_VECTOR_FILE}" CONTENT "${OAIF_NUMERIC_VECTOR_LINES}")
if(OAIF_NUMERIC_VECTOR_COUNT LESS 1)
    message(FATAL_ERROR "flattened numeric-semantics vector file is empty")
endif()
# The CTest registrations below consume the flattened text, so the only way this
# surface can weaken is if the configure-time flattening changed a token's spelling
# while still producing the right line count. Three pinned tokens probe that, one
# per way an argument can reach the evaluators:
#   -2147483649  a JSON NUMBER, below INT32_MIN, present in
#                test-vectors/d03-integer-edge-v1.json and
#                test-vectors/d03-saturation-v1.json and in no vector id. This is
#                the only probe of numeric rendering: if string(JSON GET) ever
#                returns a number through anything other than its exact decimal
#                text, configure fails loudly here instead of handing the
#                evaluators silently different arguments.
#   -9007199254740993  the same boundary value as a JSON STRING. The d03 families
#                encode 2**53 + 1 quoted precisely so no JSON number parse can
#                round it, so this probes that a quoted value is handed back
#                unquoted and unmodified rather than any number formatting.
#   half_away  a rounding-mode name, i.e. a bare JSON string token. Note it also
#                occurs inside vector ids, so on its own it would pass even if
#                argument flattening were broken; it is kept for the argument
#                ordering it proves together with the two above, not as the sole
#                guard on any token class.
foreach(oaif_flatten_probe IN ITEMS "-2147483649" "-9007199254740993" "half_away")
    string(FIND "${OAIF_NUMERIC_VECTOR_LINES}" "${oaif_flatten_probe}"
           oaif_flatten_probe_offset)
    if(oaif_flatten_probe_offset EQUAL -1)
        message(FATAL_ERROR
                "flattened numeric-semantics vector text lost the token "
                "${oaif_flatten_probe}: the configure-time JSON flattening above is "
                "not preserving the pinned vector arguments, so the native CTest "
                "surface would evaluate text that is not the drafted vectors")
    endif()
endforeach()

add_executable(numeric_semantics_vectors_c tests/native/numeric_semantics_vectors.c)
set_target_properties(numeric_semantics_vectors_c PROPERTIES
    C_STANDARD 11 C_STANDARD_REQUIRED YES C_EXTENSIONS NO)
add_test(NAME numeric_semantics_vectors_c
         COMMAND numeric_semantics_vectors_c "${OAIF_NUMERIC_VECTOR_FILE}")
# Each evaluator reports how many vector lines it evaluated; requiring the exact
# flattened count stops an empty or truncated input from passing silently.
set_tests_properties(numeric_semantics_vectors_c PROPERTIES
    PASS_REGULAR_EXPRESSION "vectors evaluated: ${OAIF_NUMERIC_VECTOR_COUNT}")

# The C++ evaluators are registered only where a C++ compiler is present: the
# review project declares LANGUAGES C, and a host without a C++ compiler must
# still be able to configure and build the C surface. The C++ side is
# compile-tested on every CI runner that provides one, and the Python gate
# records which languages actually ran.
check_language(CXX)
if(CMAKE_CXX_COMPILER)
    enable_language(CXX)
    add_executable(numeric_semantics_vectors_cpp
        tests/native/numeric_semantics_vectors.cpp)
    set_target_properties(numeric_semantics_vectors_cpp PROPERTIES
        CXX_STANDARD 11 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS NO)
    add_test(NAME numeric_semantics_vectors_cpp
             COMMAND numeric_semantics_vectors_cpp "${OAIF_NUMERIC_VECTOR_FILE}")
    set_tests_properties(numeric_semantics_vectors_cpp PROPERTIES
        PASS_REGULAR_EXPRESSION "vectors evaluated: ${OAIF_NUMERIC_VECTOR_COUNT}")

    # Source-level C++11 consumption of the review numeric API: self-asserting,
    # including that a refused call preserves the destination value.
    add_executable(review_numeric_api_cpp
        tests/native/review_numeric_api.cpp bindings/c/review_numeric.c)
    set_target_properties(review_numeric_api_cpp PROPERTIES
        CXX_STANDARD 11 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS NO)
    target_include_directories(review_numeric_api_cpp PRIVATE
        "${CMAKE_CURRENT_SOURCE_DIR}/api")
    add_test(NAME review_numeric_api_cpp COMMAND review_numeric_api_cpp)
else()
    message(STATUS "No C++ compiler found: the native C++ review tests "
                   "(numeric_semantics_vectors_cpp, review_numeric_api_cpp) are "
                   "not registered. C-only coverage is unaffected.")
endif()
