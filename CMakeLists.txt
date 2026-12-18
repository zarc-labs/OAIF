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

# Local review build only. No production binary ABI or license assertion.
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
# model-metadata native semantic-consistency test for the generated metadata binding.
enable_testing()
add_executable(model_metadata_test tests/native/model_metadata.c)
set_target_properties(model_metadata_test PROPERTIES
    C_STANDARD 11 C_STANDARD_REQUIRED YES C_EXTENSIONS NO)
target_link_libraries(model_metadata_test PRIVATE oaif_model_metadata)
add_test(NAME model_metadata_test COMMAND model_metadata_test)
