# Diagnostic only: source guards and exact-RVA fail traps are intentional.
if(NOT HERCULES_ENG1_SECTION_IMAGE OR NOT HERCULES_ENG3_SECTION_IMAGE)
    message(FATAL_ERROR "Game smoke requires both verified data bridges.")
endif()
set(smoke_output "${CMAKE_CURRENT_BINARY_DIR}/smoke/$<CONFIG>")
set(smoke_title_exports "${CMAKE_CURRENT_BINARY_DIR}/smoke/title.def")
file(CONFIGURE OUTPUT "${smoke_title_exports}" CONTENT
"EXPORTS
 PC_DLLEngineMain=title_0c1f0
 g_29e18 DATA
 g_2a07c DATA
 g_2a038 DATA
 g_2a068 DATA
 g_2a030 DATA
 g_2bb34 DATA
 g_2bb38 DATA
 title_07510
 title_0f460
 title_164b0
 probe_title_password_key
")
add_library(hercules_smoke_title MODULE EXCLUDE_FROM_ALL
    instrumentation/source_build_marker.c instrumentation/smoke_title_services.c
    instrumentation/title_password_probe.c native_rng.c "${smoke_title_exports}")
target_link_libraries(hercules_smoke_title PRIVATE hercules_title SDL3::SDL3-shared)
target_include_directories(hercules_smoke_title PRIVATE "${HERCULES_ROOT}/src/title")
target_compile_definitions(hercules_smoke_title PRIVATE
    HERCULES_SMOKE_TITLE_UNIT="${CMAKE_CURRENT_BINARY_DIR}/compat/u0cc90.c")
set_target_properties(hercules_smoke_title PROPERTIES PREFIX "" OUTPUT_NAME title
    RUNTIME_OUTPUT_DIRECTORY "${smoke_output}" LIBRARY_OUTPUT_DIRECTORY "${smoke_output}")
if(MSVC)
    target_link_options(hercules_smoke_title PRIVATE /INCREMENTAL:NO /MAP)
else()
    target_link_options(hercules_smoke_title PRIVATE -static-libgcc -static-libstdc++)
endif()
# Diagnostic modules always carry their source marker; smoke keeps private copies
# beside its EXE using the existing probe filenames.
add_title_host(hercules_game_smoke MODULES)
set_target_properties(hercules_game_smoke PROPERTIES EXCLUDE_FROM_ALL TRUE
    RUNTIME_OUTPUT_DIRECTORY "${smoke_output}")
target_sources(hercules_game_smoke PRIVATE
    instrumentation/startup_probe.c instrumentation/replay_state.c instrumentation/traced_slots.c
    instrumentation/eng1_probe_driver.c instrumentation/oracle_probe.c instrumentation/smoke_loader.c)
target_compile_definitions(hercules_game_smoke PRIVATE
    HERCULES_TRACE_BOOT=1 HERCULES_TRACE_ENG1=1 HERCULES_GAME_SMOKE=1)
target_link_libraries(hercules_game_smoke PRIVATE bcrypt)
add_dependencies(hercules_game_smoke hercules_smoke_title hercules_eng1_diagnostic hercules_eng3_diagnostic)
foreach(engine eng1 eng3)
    add_custom_command(TARGET hercules_game_smoke POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E copy_if_different
            "$<TARGET_FILE:hercules_${engine}_diagnostic>" "${smoke_output}/${engine}.dll"
        VERBATIM)
endforeach()

if(MSVC)
    foreach(engine eng1 eng3)
        add_custom_command(TARGET hercules_game_smoke POST_BUILD
            COMMAND ${CMAKE_COMMAND} -E copy_if_different
                "$<TARGET_PDB_FILE:hercules_${engine}_diagnostic>" "${smoke_output}" VERBATIM)
    endforeach()
endif()

# Gameplay differential (scripts/gameplay_differential.py). The call-capture
# debugger is a standalone EXE that observes a separately started smoke host;
# it links no game code. Entry counters are a separate opt-in probe build:
# engine archive objects get MSVC /Gh and the diagnostic DLLs get a private
# _penter (/Ob0 keeps source-level calls countable). Neither is part of the
# regular smoke host or any VC5 build.
add_executable(hercules_call_capture EXCLUDE_FROM_ALL instrumentation/call_capture.c)
target_link_libraries(hercules_call_capture PRIVATE dbghelp)
option(HERCULES_BUILD_ENTRY_COUNTS "Diagnostic probe build: per-function engine entry counters (/Gh)" OFF)
if(HERCULES_BUILD_ENTRY_COUNTS)
    if(NOT MSVC)
        message(FATAL_ERROR "Entry counters use MSVC /Gh.")
    endif()
    foreach(objects hercules_eng1_objects hercules_eng1_probe_archive_objects hercules_eng3_sweep_objects)
        if(TARGET ${objects})
            target_compile_options(${objects} PRIVATE /Gh /Ob0)
        endif()
    endforeach()
    foreach(engine eng1 eng3)
        foreach(target hercules_${engine}_diagnostic hercules_${engine}_probe_link_audit hercules_${engine}_sweep_link_audit)
            if(TARGET ${target})
                target_sources(${target} PRIVATE instrumentation/entry_counts.c)
                target_compile_definitions(${target} PRIVATE HERCULES_ENTRY_COUNTS_MODULE="${engine}")
            endif()
        endforeach()
    endforeach()
endif()
