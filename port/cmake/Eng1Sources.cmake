set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS
    "${HERCULES_ROOT}/config/eng1/sources.json" "${HERCULES_ROOT}/recovery.json"
    "${CMAKE_CURRENT_LIST_DIR}/eng1_sources.py")
if(MINGW)
    set(eng1_source_mode --mingw)
endif()
set(eng1_materializer "${CMAKE_CURRENT_LIST_DIR}/eng1_sources.py")
option(HERCULES_ENG1_SECTION_IMAGE "Use checked build-time original ENG1 data in modern builds" ON)
set(HERCULES_ENG1_ORIGINAL_ROOT "${HERCULES_ROOT}" CACHE PATH "Read-only checkout containing the hash-verified ENG1 oracle under assets/")
set(eng1_image_generator "${HERCULES_ROOT}/scripts/eng1_section_image.py")
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS
    "${eng1_image_generator}" "${HERCULES_ROOT}/config/eng1/section_image.json"
    "${HERCULES_ROOT}/evidence/eng1_data_evidence_manifest.json")

function(add_eng1_projection target eng1_build)
    set(image_mode)
    if(HERCULES_ENG1_SECTION_IMAGE)
        set(image_mode --section-image)
    endif()
    execute_process(COMMAND "${Python3_EXECUTABLE}" -B "${eng1_materializer}"
        "${HERCULES_ROOT}" "${eng1_build}" ${eng1_source_mode} ${image_mode} ${ARGN} COMMAND_ERROR_IS_FATAL ANY)
    include("${eng1_build}/sources.cmake")

    if(HERCULES_ENG1_SECTION_IMAGE)
        execute_process(COMMAND "${Python3_EXECUTABLE}" -B "${eng1_image_generator}"
            --root "${HERCULES_ROOT}" --output "${eng1_build}/section-image"
            --original-root "${HERCULES_ENG1_ORIGINAL_ROOT}"
            COMMAND_ERROR_IS_FATAL ANY)
        list(APPEND eng1_sources "${eng1_build}/section-image/section_traps.c")
        set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS
            "${HERCULES_ENG1_ORIGINAL_ROOT}/assets/pc/HERCULES/ENG1.DLL")
    endif()

    set(objects "${target}_objects")
    add_library(${objects} OBJECT EXCLUDE_FROM_ALL ${eng1_sources})
    if(HERCULES_ENG1_SECTION_IMAGE)
        file(GENERATE OUTPUT "${eng1_build}/section-image/objects-$<CONFIG>.txt"
            CONTENT "$<JOIN:$<TARGET_OBJECTS:${objects}>,\n>\n")
    endif()
    set(eng1_compat "${CMAKE_CURRENT_SOURCE_DIR}/compat/n2")
    target_include_directories(${objects} PRIVATE
        "${HERCULES_ROOT}/src/eng1" "${HERCULES_ROOT}/src/shared")
    if(MSVC)
        target_compile_options(${objects} PRIVATE "/FI${eng1_build}/aliases.h" "/FI${eng1_compat}/forced.h")
        if(HERCULES_ENG1_SECTION_IMAGE)
            target_compile_options(${objects} PRIVATE /Gw)
        endif()
    else()
        target_compile_options(${objects} PRIVATE
            "SHELL:-include \"${eng1_build}/aliases.h\""
            "$<$<COMPILE_LANGUAGE:C>:SHELL:-include \"${eng1_compat}/forced_c.h\">"
            "$<$<COMPILE_LANGUAGE:CXX>:SHELL:-include \"${eng1_compat}/forced_cpp.h\">"
            -fwrapv -fno-strict-aliasing -fsigned-char
            "$<$<COMPILE_LANGUAGE:C>:-fcommon;-Wno-error=int-conversion;-Wno-error=incompatible-pointer-types;-Wno-error=implicit-function-declaration>"
            "$<$<COMPILE_LANGUAGE:CXX>:-fpermissive>")
        if(HERCULES_ENG1_SECTION_IMAGE)
            target_compile_options(${objects} PRIVATE -fdata-sections)
        endif()
    endif()
    add_library(${target} STATIC EXCLUDE_FROM_ALL $<TARGET_OBJECTS:${objects}>)
    if(HERCULES_ENG1_SECTION_IMAGE)
        # The checked archive replaces source data definitions with symbolic
        # references into one image. The raw objects remain diagnostic inputs.
        add_custom_command(TARGET ${target} POST_BUILD
            COMMAND Python3::Interpreter -B "${eng1_image_generator}"
                --root "${HERCULES_ROOT}" --output "${eng1_build}/section-image"
                --original-root "${HERCULES_ENG1_ORIGINAL_ROOT}"
                --archive "$<TARGET_FILE:${target}>" --librarian "${CMAKE_AR}"
                --object-list "${eng1_build}/section-image/objects-$<CONFIG>.txt"
            VERBATIM)
    endif()
endfunction()

add_eng1_projection(hercules_eng1 "${CMAKE_CURRENT_BINARY_DIR}/eng1-compat")
# Audit the full linked dependency graph. This DLL target is a link probe only.
add_library(hercules_eng1_link_probe MODULE EXCLUDE_FROM_ALL
    "${HERCULES_ROOT}/src/eng1/eng1.def")
set_target_properties(hercules_eng1_link_probe PROPERTIES LINKER_LANGUAGE CXX)
target_link_libraries(hercules_eng1_link_probe PRIVATE "$<LINK_LIBRARY:WHOLE_ARCHIVE,hercules_eng1>")
if(MSVC)
    target_link_options(hercules_eng1_link_probe PRIVATE /OPT:NOREF /INCREMENTAL:NO)
else()
    target_link_options(hercules_eng1_link_probe PRIVATE -Wl,--no-gc-sections -static-libgcc -static-libstdc++)
endif()
