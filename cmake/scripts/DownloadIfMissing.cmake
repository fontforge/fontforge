# Distributed under the original FontForge BSD 3-clause license

#[=======================================================================[.rst:
DownloadIfMissing
-----------------

A small helper script to download or copy a file to ``DEST`` if it does
not exist. If it is found in ``SOURCE``, it is copied to ``DEST``.
Otherwise, the file is downloaded from ``URL`` and checked against ``SHA256``.

Used to download some supplementary fonts for the test suite.

#]=======================================================================]

if(EXISTS "${DEST}")
  file(SHA256 "${DEST}" destination_sha256)
  if(destination_sha256 STREQUAL SHA256)
    return()
  endif()
  file(REMOVE "${DEST}")
endif()

if(EXISTS "${SOURCE}")
  message(STATUS "Copying ${SOURCE} to ${DEST}...")
  configure_file("${SOURCE}" "${DEST}" COPYONLY)
else()
  set(download_path "${DEST}.download")
  file(REMOVE "${download_path}")
  message(STATUS "Fetching ${URL} to ${DEST}...")
  file(DOWNLOAD "${URL}" "${download_path}"
    EXPECTED_HASH "SHA256=${SHA256}"
    TLS_VERIFY ON)
  file(RENAME "${download_path}" "${DEST}")
endif()
