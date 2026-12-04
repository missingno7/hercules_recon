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
    target_link_options(hercules_smoke_title PRIVATE /INCREMENTAL:NO)
else()
    target_link_options(hercules_smoke_title PRIVATE -static-libgcc -static-libstdc++)
endif()
foreach(engine eng1 eng3)
    target_sources(hercules_${engine}_diagnostic PRIVATE instrumentation/source_build_marker.c)
    # Keep the existing probe filenames; smoke gets private copies beside its EXE.
endforeach()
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
