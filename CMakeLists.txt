cmake_minimum_required(VERSION 3.20)
project(OAIFReview LANGUAGES C)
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
install(TARGETS oaif_review_numeric EXPORT OAIFReviewTargets
        ARCHIVE DESTINATION "${CMAKE_INSTALL_LIBDIR}")
install(FILES api/oaif/review_numeric.h api/oaif/generated_envelope_metadata.h
        DESTINATION "${CMAKE_INSTALL_INCLUDEDIR}/oaif")
install(EXPORT OAIFReviewTargets NAMESPACE OAIFReview::
        DESTINATION "${CMAKE_INSTALL_LIBDIR}/cmake/OAIFReview")
configure_package_config_file(cmake/OAIFReviewConfig.cmake.in
    "${CMAKE_CURRENT_BINARY_DIR}/OAIFReviewConfig.cmake"
    INSTALL_DESTINATION "${CMAKE_INSTALL_LIBDIR}/cmake/OAIFReview")
install(FILES "${CMAKE_CURRENT_BINARY_DIR}/OAIFReviewConfig.cmake"
        DESTINATION "${CMAKE_INSTALL_LIBDIR}/cmake/OAIFReview")
