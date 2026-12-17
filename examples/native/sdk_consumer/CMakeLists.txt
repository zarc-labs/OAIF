# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
cmake_minimum_required(VERSION 3.20)
project(OAIFReviewConsumer LANGUAGES C CXX)
find_package(OAIFReview CONFIG REQUIRED COMPONENTS numeric counter)
add_executable(c_consumer c_consumer.c)
set_target_properties(c_consumer PROPERTIES C_STANDARD 11 C_STANDARD_REQUIRED YES C_EXTENSIONS NO)
target_link_libraries(c_consumer PRIVATE OAIFReview::numeric OAIFReview::counter)
add_executable(cpp_consumer cpp_consumer.cpp)
set_target_properties(cpp_consumer PROPERTIES CXX_STANDARD 11 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS NO)
target_link_libraries(cpp_consumer PRIVATE OAIFReview::numeric OAIFReview::counter)
enable_testing()
add_test(NAME c_consumer COMMAND c_consumer)
add_test(NAME cpp_consumer COMMAND cpp_consumer)
