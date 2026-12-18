# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
cmake_minimum_required(VERSION 3.20)
project(OAIFReviewConsumer LANGUAGES C CXX)
# OAIF-B01: model_metadata is REQUIRED here so CI proves the advertised component
# name actually resolves through find_package and links against an installed
# target and header. The retired codename spelling is asserted NOT to resolve in
# conformance/check_sdk_install.py.
find_package(OAIFReview CONFIG REQUIRED COMPONENTS numeric counter model_metadata)
add_executable(c_consumer c_consumer.c)
set_target_properties(c_consumer PROPERTIES C_STANDARD 11 C_STANDARD_REQUIRED YES C_EXTENSIONS NO)
target_link_libraries(c_consumer PRIVATE OAIFReview::numeric OAIFReview::counter
    OAIFReview::model_metadata)
add_executable(cpp_consumer cpp_consumer.cpp)
set_target_properties(cpp_consumer PROPERTIES CXX_STANDARD 11 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS NO)
target_link_libraries(cpp_consumer PRIVATE OAIFReview::numeric OAIFReview::counter)
enable_testing()
add_test(NAME c_consumer COMMAND c_consumer)
add_test(NAME cpp_consumer COMMAND cpp_consumer)
