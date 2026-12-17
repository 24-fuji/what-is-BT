cmake_minimum_required(VERSION 3.16)
project(my_first_bt CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(behaviortree_cpp REQUIRED)

add_executable(my_first_bt main.cpp)
target_link_libraries(my_first_bt behaviortree_cpp::behaviortree_cpp)
