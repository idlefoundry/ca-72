# The CA-72 as a VST3 plug-in: clap-wrapper's MIT VST3 wrapper around the CLAP bundle,
# built against Steinberg's MIT-licensed VST3 SDK v3.8.1_build_84 (zero GPLv3 vst3-sys).
#
# Self-contained on all three platforms:
#   - macOS:          embeds CA-72.clap in Contents/PlugIns/CA-72.clap (clap-wrapper's
#                     MACOS_EMBEDDED_CLAP_LOCATION).
#   - Linux/Windows:  embeds CA-72.clap in Contents/Resources/CA-72.clap and loads it from
#                     inside the bundle via embedded_clap_entry.cpp (STATICALLY_LINKED_CLAP_ENTRY).
#
# Built by scripts/vst3.sh, which passes VST3_SDK_ROOT, CA72_VERSION, and CA72_CLAP
# (and honours CLAP_WRAPPER_DIR, CLAP_SDK_DIR, VST3_SDK_DIR).
cmake_minimum_required(VERSION 3.27)
cmake_policy(SET CMP0091 NEW)
if(APPLE)
    set(CMAKE_OSX_DEPLOYMENT_TARGET 11.0 CACHE STRING "")
endif()
if(WIN32)
    set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")
endif()
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
set(CMAKE_CXX_VISIBILITY_PRESET hidden)
set(CMAKE_VISIBILITY_INLINES_HIDDEN ON)

set(CA72_VERSION "0.3.2" CACHE STRING "CA-72 version")
project(ca72-vst3 VERSION ${CA72_VERSION} LANGUAGES C CXX)
if(APPLE)
    enable_language(OBJC OBJCXX)
endif()

get_filename_component(CA72_THIRD_PARTY "${CMAKE_CURRENT_LIST_DIR}/../../third_party/kit" ABSOLUTE)
set(_default_clap_wrapper "${CA72_THIRD_PARTY}/clap-wrapper")
if(DEFINED ENV{CLAP_WRAPPER_DIR} AND NOT "$ENV{CLAP_WRAPPER_DIR}" STREQUAL "")
    set(_default_clap_wrapper "$ENV{CLAP_WRAPPER_DIR}")
endif()
set(_default_clap_sdk "${CA72_THIRD_PARTY}/clap")
if(DEFINED ENV{CLAP_SDK_DIR} AND NOT "$ENV{CLAP_SDK_DIR}" STREQUAL "")
    set(_default_clap_sdk "$ENV{CLAP_SDK_DIR}")
endif()
set(_default_vst3_sdk "")
if(DEFINED ENV{VST3_SDK_DIR} AND NOT "$ENV{VST3_SDK_DIR}" STREQUAL "")
    set(_default_vst3_sdk "$ENV{VST3_SDK_DIR}")
endif()

set(CLAP_WRAPPER_ROOT "${_default_clap_wrapper}" CACHE PATH "clap-wrapper's sources")
set(CLAP_SDK_ROOT "${_default_clap_sdk}" CACHE PATH "the CLAP headers")
set(VST3_SDK_ROOT "${_default_vst3_sdk}" CACHE PATH "Steinberg VST3 SDK v3.8.1_build_84 (MIT) checkout")
set(CA72_CLAP "" CACHE PATH "Built CA-72.clap bundle/binary to embed inside CA-72.vst3")

if(NOT EXISTS "${CLAP_WRAPPER_ROOT}/CMakeLists.txt")
    message(FATAL_ERROR "ca72-vst3: CLAP_WRAPPER_ROOT (${CLAP_WRAPPER_ROOT}) does not contain clap-wrapper")
endif()
if(NOT EXISTS "${CLAP_SDK_ROOT}/include/clap/clap.h")
    message(FATAL_ERROR "ca72-vst3: CLAP_SDK_ROOT (${CLAP_SDK_ROOT}) does not contain CLAP headers")
endif()
if(NOT EXISTS "${VST3_SDK_ROOT}/public.sdk/source/main/pluginfactory.cpp")
    message(FATAL_ERROR "ca72-vst3: VST3_SDK_ROOT (${VST3_SDK_ROOT}) must point to Steinberg VST3 SDK v3.8.1_build_84 (MIT)")
endif()
if(NOT EXISTS "${CA72_CLAP}")
    message(FATAL_ERROR "ca72-vst3: CA72_CLAP (${CA72_CLAP}) does not exist; build CA-72.clap first so CA-72.vst3 is self-contained")
endif()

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
    WINDOWS_FOLDER_VST3 TRUE
)
if(APPLE)
    list(APPEND CA72_VST3_ARGS MACOS_EMBEDDED_CLAP_LOCATION "${CA72_CLAP}")
endif()
target_add_vst3_wrapper(${CA72_VST3_ARGS})

# Bridge clap-wrapper's `iid` usage in wrapasvst3.h with VST3 SDK v3.8.1_build_84's `_iid`.
if(MSVC)
    set(_vst3_compat_flag "/FI${CMAKE_CURRENT_LIST_DIR}/vst3sdk_compat.h")
else()
    set(_vst3_compat_flag "-include" "${CMAKE_CURRENT_LIST_DIR}/vst3sdk_compat.h")
endif()
set_source_files_properties(
    "${CLAP_WRAPPER_ROOT}/src/wrapasvst3.cpp"
    "${CLAP_WRAPPER_ROOT}/src/wrapasvst3_entry.cpp"
    PROPERTIES COMPILE_OPTIONS "${_vst3_compat_flag}"
)

if(NOT APPLE)
    target_compile_definitions(clap-wrapper-shared-detail PRIVATE STATICALLY_LINKED_CLAP_ENTRY=1)
    target_sources(ca72-vst3 PRIVATE "${CMAKE_CURRENT_LIST_DIR}/embedded_clap_entry.cpp")
    target_compile_definitions(ca72-vst3 PRIVATE EMBEDDED_CLAP_FILENAME="CA-72.clap")
    add_custom_command(TARGET ca72-vst3 POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E make_directory "$<TARGET_FILE_DIR:ca72-vst3>/../Resources"
        COMMAND ${CMAKE_COMMAND} -E copy "${CA72_CLAP}" "$<TARGET_FILE_DIR:ca72-vst3>/../Resources/CA-72.clap"
        COMMENT "Embedding CA-72.clap inside CA-72.vst3/Contents/Resources/"
    )
endif()

# Exercise the finished bundle with the SDK's native Linux host.
if(CMAKE_SYSTEM_NAME STREQUAL "Linux")
    set(hosting "${VST3_SDK_ROOT}/public.sdk/source/vst/hosting")
    add_executable(arp-roundtrip EXCLUDE_FROM_ALL
        arp_roundtrip.cpp
        ${hosting}/hostclasses.cpp
        ${hosting}/pluginterfacesupport.cpp
        ${hosting}/module.cpp
        ${hosting}/module_linux.cpp
    )
    target_link_libraries(arp-roundtrip PRIVATE base-sdk-vst3 ${CMAKE_DL_LIBS})
endif()
