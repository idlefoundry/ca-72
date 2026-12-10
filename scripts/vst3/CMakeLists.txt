# The CA-72 as a VST3 plug-in: clap-wrapper's MIT VST3 wrapper around the CLAP bundle,
# built against Steinberg's MIT-licensed VST3 SDK 3.8+ (zero GPLv3 vst3-sys).
#
# Configure with either a local Steinberg VST3 SDK 3.8+ checkout (-DVST3_SDK_ROOT=/path/to/vst3sdk)
# or -DCLAP_WRAPPER_DOWNLOAD_DEPENDENCIES=ON, plus -DCA72_VERSION=<ver> (and -DCA72_CLAP=<path>
# on macOS to embed the CLAP inside the .vst3 bundle).
cmake_minimum_required(VERSION 3.21)
if(APPLE)
    set(CMAKE_OSX_DEPLOYMENT_TARGET 11.0 CACHE STRING "")
endif()
set(CMAKE_CXX_STANDARD 17)

set(CA72_VERSION "0.3.2" CACHE STRING "CA-72 version")
project(ca72-vst3 VERSION ${CA72_VERSION} LANGUAGES C CXX)

get_filename_component(CA72_THIRD_PARTY "${CMAKE_CURRENT_LIST_DIR}/../../third_party" ABSOLUTE)
set(CLAP_WRAPPER_ROOT "${CA72_THIRD_PARTY}/clap-wrapper" CACHE PATH "clap-wrapper's sources")
set(CLAP_SDK_ROOT "${CA72_THIRD_PARTY}/clap" CACHE PATH "the CLAP headers")
set(VST3_SDK_ROOT "" CACHE PATH "Steinberg VST3 SDK 3.8+ (MIT) checkout")

add_subdirectory(${CLAP_WRAPPER_ROOT} clap-wrapper EXCLUDE_FROM_ALL)

add_library(ca72-vst3 MODULE)
set(CA72_VST3_ARGS
    TARGET ca72-vst3
    OUTPUT_NAME "CA-72"
    SUPPORTS_ALL_NOTE_EXPRESSIONS TRUE
    # Hex encoding of b"IdleFoundryCA72!" (legacy VST3 class ID preserved)
    SINGLE_PLUGIN_TUID "49646C65466F756E6472794341373221"
    BUNDLE_IDENTIFIER "com.idlefoundry.ca-72.vst3"
    BUNDLE_VERSION "${CA72_VERSION}"
)
if(APPLE AND DEFINED CA72_CLAP)
    list(APPEND CA72_VST3_ARGS MACOS_EMBEDDED_CLAP_LOCATION "${CA72_CLAP}")
endif()
target_add_vst3_wrapper(${CA72_VST3_ARGS})
