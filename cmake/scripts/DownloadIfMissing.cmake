# Distributed under the original FontForge BSD 3-clause license

#[=======================================================================[.rst:
DownloadIfMissing
-----------------

A small helper script to copy a file to ``DEST`` if it does not exist.
If it is found in ``SOURCE``, it is copied to ``DEST``. Otherwise, the file
at ``RELATIVE_PATH`` in ``REPO`` is retrieved via a sparse Git checkout.

Used to download some supplementary fonts for the test suite.

#]=======================================================================]

if(NOT EXISTS "${DEST}")
  if(EXISTS "${SOURCE}")
    message(STATUS "Copying ${SOURCE} to ${DEST}...")
    configure_file("${SOURCE}" "${DEST}" COPYONLY)
  else()
    find_program(GIT_EXECUTABLE git)
    if(NOT GIT_EXECUTABLE)
      message(FATAL_ERROR "Git is required to retrieve ${RELATIVE_PATH} from ${REPO}")
    endif()

    set(checkout_dir "${DEST}.git-checkout")
    file(REMOVE_RECURSE "${checkout_dir}")
    message(STATUS "Fetching ${RELATIVE_PATH} from ${REPO}...")

    function(run_git)
      execute_process(COMMAND "${GIT_EXECUTABLE}" ${ARGN}
        RESULT_VARIABLE git_result)
      if(NOT git_result STREQUAL "0")
        file(REMOVE_RECURSE "${checkout_dir}")
        message(FATAL_ERROR "Git command failed: ${ARGN} (${git_result})")
      endif()
    endfunction()

    run_git(clone --depth 1 --filter=blob:none --no-checkout -- "${REPO}" "${checkout_dir}")
    run_git(-C "${checkout_dir}" sparse-checkout init --no-cone)
    run_git(-C "${checkout_dir}" sparse-checkout set --no-cone -- "/${RELATIVE_PATH}")
    run_git(-C "${checkout_dir}" checkout)

    if(NOT EXISTS "${checkout_dir}/${RELATIVE_PATH}")
      file(REMOVE_RECURSE "${checkout_dir}")
      message(FATAL_ERROR "${RELATIVE_PATH} was not found in ${REPO}")
    endif()
    configure_file("${checkout_dir}/${RELATIVE_PATH}" "${DEST}" COPYONLY)
    file(REMOVE_RECURSE "${checkout_dir}")
  endif()
endif()
