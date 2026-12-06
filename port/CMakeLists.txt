cmake_minimum_required(VERSION 3.24)
project(hercules_native LANGUAGES C CXX)

if(NOT WIN32 OR NOT CMAKE_SIZEOF_VOID_P EQUAL 4)
    message(FATAL_ERROR "The live TITLE interface requires a Windows x86 compiler.")
endif()

set(HERCULES_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/..")
set(CMAKE_C_STANDARD 17)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
option(HERCULES_BUILD_BOOT_PROBE "Build a separate host with startup tracing" OFF)
option(HERCULES_BUILD_ENG1_INIT_PROBE "Enable the separate ENG1 fail-on-entry diagnostic" OFF)
option(HERCULES_BUILD_SCENE_CAPTURE "Record port-side L1 SceneFrames in the separate diagnostic only" OFF)
option(HERCULES_BUILD_SCENE_EXTRACTION "Extract read-only engine L2 scenes in the separate diagnostic only" OFF)
option(HERCULES_BUILD_SCENE_NOTIFICATIONS "Enable narrow ENG1 source scene notices in extraction probes" ON)
option(HERCULES_BUILD_MODERN_RENDERER "Enable the optional live SDL GPU backend in the engine probe only" OFF)
if(HERCULES_BUILD_MODERN_RENDERER AND NOT HERCULES_BUILD_SCENE_EXTRACTION)
    message(FATAL_ERROR "Modern renderer requires the read-only L2 scene extraction probe.")
endif()
if(HERCULES_BUILD_SCENE_EXTRACTION AND NOT HERCULES_BUILD_ENG1_INIT_PROBE)
    message(FATAL_ERROR "Scene extraction requires the optional engine diagnostic target.")
endif()
if(HERCULES_BUILD_SCENE_CAPTURE AND NOT HERCULES_BUILD_ENG1_INIT_PROBE)
    message(FATAL_ERROR "Scene capture requires the optional ENG1 diagnostic target.")
endif()

option(HERCULES_BUILD_GAME_SMOKE "Enable non-production source DLL switching smoke host" OFF)
if(HERCULES_BUILD_GAME_SMOKE)
    set(HERCULES_BUILD_ENG1_INIT_PROBE ON)
    set(HERCULES_BUILD_ENG3_DIAGNOSTIC ON)
endif()

find_package(SDL3 3.4.16 EXACT REQUIRED CONFIG COMPONENTS SDL3-shared)
find_package(Python3 REQUIRED COMPONENTS Interpreter)
include(cmake/TitleSources.cmake)
include(cmake/Eng1Sources.cmake)
option(HERCULES_BUILD_ENG3_DIAGNOSTIC "Enable the separate ENG3 source diagnostic" OFF)
if(HERCULES_BUILD_ENG3_DIAGNOSTIC)
    include(cmake/Eng3SweepProbe.cmake)
endif()
add_subdirectory("${HERCULES_ROOT}/renderer_contract" renderer_contract EXCLUDE_FROM_ALL)

set(compat_title_units r16110 u0cc90)
if(MINGW)
    list(APPEND compat_title_units u02b70 u0c1f0)
    set(compat_title_options --mingw)
endif()
foreach(unit IN LISTS compat_title_units)
    set(original "${HERCULES_ROOT}/src/title/${unit}.c")
    set(compat "${CMAKE_CURRENT_BINARY_DIR}/compat/${unit}.c")
    add_custom_command(OUTPUT "${compat}"
        COMMAND Python3::Interpreter -B "${CMAKE_CURRENT_SOURCE_DIR}/compat/title_unit.py"
            "${original}" "${compat}" ${compat_title_options}
        DEPENDS "${original}" "${CMAKE_CURRENT_SOURCE_DIR}/compat/title_unit.py"
        VERBATIM)
    set_source_files_properties("${compat}" PROPERTIES
        INCLUDE_DIRECTORIES "${HERCULES_ROOT}/src/title")
    list(REMOVE_ITEM title_sources "${original}")
    list(APPEND title_sources "${compat}")
endforeach()

add_library(hercules_title STATIC ${title_sources})
if(MSVC)
    target_compile_options(hercules_title PRIVATE "/FI${CMAKE_CURRENT_SOURCE_DIR}/compat/title_context.h")
    set_source_files_properties("${HERCULES_ROOT}/src/title/u06350.c" PROPERTIES
        COMPILE_OPTIONS "/FI${CMAKE_CURRENT_SOURCE_DIR}/compat/title_card_io.h")
elseif(CMAKE_C_COMPILER_ID STREQUAL "GNU" AND MINGW)
    # C17 retains the original no-prototype call form. GCC uses common symbols
    # for the tentative storage contributions and treats signed overflow as x86 wrap.
    target_compile_options(hercules_title PRIVATE
        "SHELL:-include \"${CMAKE_CURRENT_SOURCE_DIR}/compat/title_context.h\""
        -fwrapv -fno-strict-aliasing -fsigned-char
        "$<$<COMPILE_LANGUAGE:C>:-fcommon;-Wno-error=int-conversion;-Wno-error=incompatible-pointer-types;-Wno-error=implicit-function-declaration>"
        "$<$<COMPILE_LANGUAGE:CXX>:-fpermissive>")
    set_source_files_properties("${HERCULES_ROOT}/src/title/u06350.c" PROPERTIES
        COMPILE_OPTIONS "-include;${CMAKE_CURRENT_SOURCE_DIR}/compat/title_card_io.h")
else()
    message(FATAL_ERROR "Use the MSVC x86 or MinGW x86 preset.")
endif()

# The original table has four data addresses, two scalars, and 244 code
# addresses in positions 6 through 249. Every unbound code word gets its own
# caller-cleaned, non-returning error callback.
set(slot_declarations "")
foreach(slot RANGE 6 249)
    string(APPEND slot_declarations "TITLE_HOST_SLOT(${slot})\n")
endforeach()
file(CONFIGURE OUTPUT "${CMAKE_CURRENT_BINARY_DIR}/title_host_slots.inc" CONTENT "${slot_declarations}")

set(host_compat_sources "")
foreach(unit host_rnc_02530.c exe_helpers.c archive_lifecycle.c archive_fatal.c
        mci_readiness.cpp cleanup_services.c host_engine_select.c host_engine_dispatch.c
        host_palette_entries.cpp graphics_palette.cpp graphics_palette_helpers.cpp
        host_color_fill.cpp graphics_lock.cpp graphics_unlock.cpp graphics_update.cpp display_mode_setter.c
        host_psx_shim_01bd0.c host_setup.c host_gpu_0a3a0.c
        host_movie_05350.cpp host_graphics_06440.cpp
        host_sound_015d0.cpp host_music.c host_libsnd_0bf20.c audio_cleanup_dependencies.c
        host_sound_voice_0f7c0.cpp host_warm_delivery.cpp host_input.c audio_small_helpers.c
        host_timing_dispatch_5f20.c host_cd_timer.c host_config_readers.c cleanup_registry.c
        host_sound_bank.cpp host_sound_channels.cpp audio_bank_release.cpp
        host_cd_play.c mci_pause.c host_cd_resume.c)
    set(original "${HERCULES_ROOT}/src/pc/${unit}")
    set(compat "${CMAKE_CURRENT_BINARY_DIR}/compat/${unit}")
    add_custom_command(OUTPUT "${compat}"
        COMMAND Python3::Interpreter -B "${CMAKE_CURRENT_SOURCE_DIR}/compat/host_units.py"
            "${original}" "${compat}"
        DEPENDS "${original}" "${CMAKE_CURRENT_SOURCE_DIR}/compat/host_units.py"
            "${CMAKE_CURRENT_SOURCE_DIR}/compat/native_graphics.h"
        VERBATIM)
    set_source_files_properties("${compat}" PROPERTIES
        INCLUDE_DIRECTORIES "${HERCULES_ROOT}/src/pc;${CMAKE_CURRENT_SOURCE_DIR}")
    list(APPEND host_compat_sources "${compat}")
endforeach()

# archive_positions.c still declares the position array as a separate extern;
# its storage is a member of the complete archive allocation. Compile the same
# member-build form (scripts/member_storage.py) without editing the source.
set(archive_positions_owner "${HERCULES_ROOT}/src/pc/archive_array_prefixes.c")
set(archive_member_sources "")
foreach(unit archive_positions archive_backend archive_read)
    set(original "${HERCULES_ROOT}/src/pc/${unit}.c")
    set(view "${CMAKE_CURRENT_BINARY_DIR}/compat/${unit}.c")
    add_custom_command(OUTPUT "${view}"
        COMMAND Python3::Interpreter -B "${CMAKE_CURRENT_SOURCE_DIR}/compat/member_units.py"
            "${original}" "${archive_positions_owner}"
            _g_archive_array_state_5177d0 "${view}"
        DEPENDS "${original}" "${archive_positions_owner}"
            "${CMAKE_CURRENT_SOURCE_DIR}/compat/member_units.py" "${HERCULES_ROOT}/scripts/member_storage.py"
        VERBATIM)
    list(APPEND archive_member_sources "${view}")
endforeach()

set(raster_original "${HERCULES_ROOT}/src/pc/host_raster_0c2e0.c")
set(raster_view "${CMAKE_CURRENT_BINARY_DIR}/compat/host_raster_0c2e0.c")
add_custom_command(OUTPUT "${raster_view}"
    COMMAND Python3::Interpreter -B "${CMAKE_CURRENT_SOURCE_DIR}/compat/raster_unit.py"
        "${raster_original}" "${raster_view}"
    DEPENDS "${raster_original}" "${CMAKE_CURRENT_SOURCE_DIR}/compat/raster_unit.py"
    VERBATIM)
set(raster_provider "${raster_view}")
set_source_files_properties("${raster_view}" PROPERTIES INCLUDE_DIRECTORIES "${HERCULES_ROOT}/src/pc")
if(MINGW)
    # This one canonical TU uses MS inline assembly. Its x86 COFF object
    # has the same cdecl boundary and no MSVC runtime dependency.
    if(NOT EXISTS "${HERCULES_MSVC_RASTER_COMPILER}")
        message(FATAL_ERROR "Set HERCULES_MSVC_RASTER_COMPILER to the x86 MSVC cl.exe.")
    endif()
    get_filename_component(raster_tool_bin "${HERCULES_MSVC_RASTER_COMPILER}" DIRECTORY)
    get_filename_component(raster_tool_headers "${raster_tool_bin}/../../../include" ABSOLUTE)
    set(raster_provider "${CMAKE_CURRENT_BINARY_DIR}/compat/host_raster_0c2e0.obj")
    add_custom_command(OUTPUT "${raster_provider}"
        COMMAND "${HERCULES_MSVC_RASTER_COMPILER}" /nologo /c /O2 /TC /Zl /DWIN32_LEAN_AND_MEAN
            "/I${HERCULES_ROOT}/src/pc" "/I${raster_tool_headers}"
            "/I${HERCULES_MSVC_RASTER_SDK}/um" "/I${HERCULES_MSVC_RASTER_SDK}/shared"
            "/I${HERCULES_MSVC_RASTER_SDK}/ucrt"
            "/Fo${raster_provider}" "${raster_view}"
        DEPENDS "${raster_view}" "${HERCULES_ROOT}/src/pc/host_graphics_table_storage.h"
        VERBATIM)
    set_source_files_properties("${raster_provider}" PROPERTIES EXTERNAL_OBJECT TRUE)
endif()

add_library(hercules_title_host_services STATIC
    ${host_compat_sources}
    "${raster_provider}"
    "${HERCULES_ROOT}/src/pc/archive_names.c"
    "${HERCULES_ROOT}/src/pc/archive_storage.c"
    "${HERCULES_ROOT}/src/pc/archive_scratch_storage.c"
    "${HERCULES_ROOT}/src/pc/archive_array_prefixes.c"
    ${archive_member_sources}
    "${HERCULES_ROOT}/src/pc/archive_shutdown.c"
    "${HERCULES_ROOT}/src/pc/virtual_file.c"
    "${HERCULES_ROOT}/src/pc/public_file_handles.c"
    "${HERCULES_ROOT}/src/pc/host_file_prepare.c"
    "${HERCULES_ROOT}/src/pc/host_file_callbacks.c"
    "${HERCULES_ROOT}/src/pc/host_file_callback_formats.c"
    "${HERCULES_ROOT}/src/pc/host_file_open_close.c"
    "${HERCULES_ROOT}/src/pc/host_sector_io.c"
    "${HERCULES_ROOT}/src/pc/host_resource_storage.c"
    "${HERCULES_ROOT}/src/pc/host_source_backing_storage.c"
    "${HERCULES_ROOT}/src/pc/host_music_storage.c"
    "${HERCULES_ROOT}/src/pc/host_music_paths.c"
    "${HERCULES_ROOT}/src/pc/host_sfx.c"
    "${HERCULES_ROOT}/src/pc/host_sfx_storage.c"
    "${HERCULES_ROOT}/src/pc/host_sound_bank_storage.c"
    "${HERCULES_ROOT}/src/pc/host_sound_scratch_storage.c"
    "${HERCULES_ROOT}/src/pc/host_sound_channel_storage.cpp"
    "${HERCULES_ROOT}/src/pc/host_sound_startup_storage.c"
    "${HERCULES_ROOT}/src/pc/host_sound_startup.cpp"
    "${HERCULES_ROOT}/src/pc/sound_bank_storage.cpp"
    "${HERCULES_ROOT}/src/pc/host_sound_decoder.c"
    "${HERCULES_ROOT}/src/pc/host_sound_decoder_tables.c"
    "${HERCULES_ROOT}/src/pc/host_callback_protocol.c"
    "${HERCULES_ROOT}/src/pc/host_callback_storage.c"
    "${HERCULES_ROOT}/src/pc/fatal_storage.c"
    "${HERCULES_ROOT}/src/pc/fatal_cleanup_chain.c"
    "${HERCULES_ROOT}/src/pc/host_normal_exit.c"
    "${HERCULES_ROOT}/src/pc/host_warm_delivery_storage.cpp"
    "${HERCULES_ROOT}/src/pc/host_input_packet_storage.c"
    "${HERCULES_ROOT}/src/pc/host_libsnd_storage.c"
    "${HERCULES_ROOT}/src/pc/host_startup_storage.c"
    "${HERCULES_ROOT}/src/pc/host_startup_guard.c"
    "${HERCULES_ROOT}/src/pc/host_config_helpers.c"
    "${HERCULES_ROOT}/src/pc/host_config_context_setters.c"
    "${HERCULES_ROOT}/src/pc/host_engine_switch.c"
    "${HERCULES_ROOT}/src/pc/host_engine_storage.c"
    "${HERCULES_ROOT}/src/pc/host_dispatch_flag_cell_7a01fc.c"
    "${HERCULES_ROOT}/src/pc/host_timing_cell_91c470.c"
    "${HERCULES_ROOT}/src/pc/host_timing_cell_91c474.c"
    "${HERCULES_ROOT}/src/pc/host_engine_buffer_storage.c"
    "${HERCULES_ROOT}/src/pc/host_restart_selector.c"
    "${HERCULES_ROOT}/src/pc/host_restart_state.c"
    "${HERCULES_ROOT}/src/pc/host_packed_code.c"
    "${HERCULES_ROOT}/src/pc/host_registry_04b10.c"
    "${HERCULES_ROOT}/src/pc/audio_gain_storage.c"
    "${HERCULES_ROOT}/src/shared/registry_storage.c"
    "${HERCULES_ROOT}/src/shared/registry_literals.c"
    "${HERCULES_ROOT}/src/pc/host_zero_callback.c"
    "${HERCULES_ROOT}/src/pc/host_sequence.c"
    "${HERCULES_ROOT}/src/pc/host_sequence_storage.c"
    "${HERCULES_ROOT}/src/pc/host_setup_storage.c"
    "${HERCULES_ROOT}/src/pc/host_return_one.c"
    "${HERCULES_ROOT}/src/pc/frame_chain_write.c"
    "${HERCULES_ROOT}/src/pc/host_frame_adapters.c"
    "${HERCULES_ROOT}/src/pc/host_mode_packet.c"
    "${HERCULES_ROOT}/src/pc/host_psx_shim_041a0.c"
    "${HERCULES_ROOT}/src/pc/host_psx_storage.c"
    "${HERCULES_ROOT}/src/pc/host_gpu_storage.c"
    "${HERCULES_ROOT}/src/pc/host_gte_0b2f0.c"
    "${HERCULES_ROOT}/src/pc/host_gte_storage.c"
    "${HERCULES_ROOT}/src/pc/host_gte_lookup_storage.c"
    "${HERCULES_ROOT}/src/pc/host_callback_42e0.c"
    "${HERCULES_ROOT}/src/pc/host_callback_leaves.c"
    "${HERCULES_ROOT}/src/pc/host_cd_shim_0a150.c"
    "${HERCULES_ROOT}/src/pc/mci_storage.c"
    "${HERCULES_ROOT}/src/pc/host_graphics_table_storage.c"
    "${HERCULES_ROOT}/src/pc/host_graphics_startup_storage.c"
    "${HERCULES_ROOT}/src/pc/graphics_lock_storage.c"
    "${HERCULES_ROOT}/src/pc/host_color_cache.c"
    "${HERCULES_ROOT}/src/pc/graphics_storage.cpp"
    "${HERCULES_ROOT}/src/pc/host_graphics_tables.cpp"
    "${HERCULES_ROOT}/src/pc/packet_command_setters.c"
    "${HERCULES_ROOT}/src/pc/packet_field_neighbors.c"
    "${HERCULES_ROOT}/src/pc/host_diagnostic.c"
    "${HERCULES_ROOT}/src/pc/host_pool_compact_format.c"
    "${HERCULES_ROOT}/src/pc/host_pool_counts.c"
    "${HERCULES_ROOT}/src/pc/host_pool_formats.c"
    "${HERCULES_ROOT}/src/pc/host_pool_lifecycle_repaired.c"
    "${HERCULES_ROOT}/src/pc/host_pool_repaired.c"
    "${HERCULES_ROOT}/src/pc/host_pool_storage.c"
    "${HERCULES_ROOT}/src/pc/host_pool_shrink.c"
    "${HERCULES_ROOT}/src/pc/host_pool_shrink_format.c"
    "${HERCULES_ROOT}/src/pc/host_arena_reset.c"
    "${HERCULES_ROOT}/src/pc/host_arena_reset_format.c"
    "${HERCULES_ROOT}/src/pc/pool_reverse_copy.c"
    "${HERCULES_ROOT}/src/pc/interface_callbacks.c")
target_compile_definitions(hercules_title_host_services PRIVATE DIRECTSOUND_VERSION=0x0300)
if(MINGW)
    target_compile_options(hercules_title_host_services PRIVATE -fwrapv -fno-strict-aliasing -fsigned-char)
endif()

function(add_title_host target)
    add_executable(${target} title_host.c asset_archive.c host_context.c host_clock.c native_profile.c native_rng.c
        audio_bank.c native_cd.c cpu_video.c window_video.c render/renderer.c)
    target_compile_definitions(${target} PRIVATE HERCULES_CHECKOUT_ASSETS="${HERCULES_ROOT}/assets")
    if(MINGW)
        target_link_options(${target} PRIVATE -static-libgcc -static-libstdc++)
    elseif(MSVC)
        # The provider landing gate resolves archive extraction from this map.
        target_link_options(${target} PRIVATE /MAP)
    endif()
    target_include_directories(${target} PRIVATE "${CMAKE_CURRENT_BINARY_DIR}")
    if(NOT ARGV1 STREQUAL "MODULES")
        target_link_libraries(${target} PRIVATE hercules_title)
    endif()
    target_link_libraries(${target} PRIVATE hercules_title_host_services
        hercules_renderer_contract SDL3::SDL3-shared winmm dsound gdi32 user32)
    add_custom_command(TARGET ${target} POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E copy_if_different
            "$<TARGET_FILE:SDL3::SDL3-shared>" "$<TARGET_FILE_DIR:${target}>"
        VERBATIM)
endfunction()

add_title_host(hercules_title_host)
if(HERCULES_BUILD_BOOT_PROBE)
    add_title_host(hercules_title_probe)
    target_sources(hercules_title_probe PRIVATE
        instrumentation/startup_probe.c instrumentation/replay_state.c instrumentation/traced_slots.c)
    target_link_libraries(hercules_title_probe PRIVATE bcrypt)
    target_compile_definitions(hercules_title_probe PRIVATE HERCULES_TRACE_BOOT=1)
endif()

if(HERCULES_BUILD_ENG1_INIT_PROBE)
    include(cmake/Eng1InitProbe.cmake)
    if(HERCULES_BUILD_SCENE_CAPTURE)
        target_sources(hercules_eng1_probe PRIVATE render/scene_capture.c)
        target_compile_definitions(hercules_eng1_probe PRIVATE HERCULES_SCENE_CAPTURE=1)
    endif()
    if(HERCULES_BUILD_SCENE_EXTRACTION)
        include(cmake/SceneExtraction.cmake)
        if(NOT TARGET hercules_eng3_diagnostic)
            message(FATAL_ERROR "Scene extraction requires the source-built ENG3 diagnostic.")
        endif()
        hercules_scene_engine(hercules_eng3_diagnostic)
        hercules_scene_eng1(hercules_eng1_diagnostic)
        hercules_scene_probe(hercules_eng1_probe)
    endif()
    if(HERCULES_BUILD_MODERN_RENDERER)
        target_sources(hercules_eng1_probe PRIVATE modern/modern.cpp modern/scene_mesh.cpp)
        target_compile_definitions(hercules_eng1_probe PRIVATE HERCULES_MODERN_RENDERER=1)
    endif()
endif()

# ENG3 can exercise TITLE's password route without building an ENG1 module.
if(HERCULES_BUILD_ENG3_DIAGNOSTIC AND NOT HERCULES_BUILD_ENG1_INIT_PROBE)
    add_title_host(hercules_eng3_probe)
    set_target_properties(hercules_eng3_probe PROPERTIES EXCLUDE_FROM_ALL TRUE)
    target_sources(hercules_eng3_probe PRIVATE
        instrumentation/startup_probe.c instrumentation/replay_state.c instrumentation/traced_slots.c
        instrumentation/eng1_probe_driver.c instrumentation/title_password_probe.c instrumentation/oracle_probe.c)
    target_compile_definitions(hercules_eng3_probe PRIVATE HERCULES_TRACE_BOOT=1 HERCULES_TRACE_ENG1=1)
    target_link_libraries(hercules_eng3_probe PRIVATE bcrypt)
    add_dependencies(hercules_eng3_probe hercules_eng3_diagnostic)
endif()

if(HERCULES_BUILD_GAME_SMOKE)
    include(cmake/GameSmoke.cmake)
    if(HERCULES_BUILD_SCENE_EXTRACTION)
        hercules_scene_probe(hercules_game_smoke)
    endif()
    if(HERCULES_BUILD_MODERN_RENDERER)
        target_sources(hercules_game_smoke PRIVATE modern/modern.cpp modern/scene_mesh.cpp)
        target_compile_definitions(hercules_game_smoke PRIVATE HERCULES_MODERN_RENDERER=1)
    endif()
endif()
