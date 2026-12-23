# Changelog

## Unreleased

* Fixed the APK provider splitting package names that contain a hyphen,
  such as `krb5-libs`, at the first hyphen.

## 0.4.0

* Added support for multiple file paths to CLI.
* Added prioritization of package information providers to favor
  faster providers over slow ones.

## 0.3.0

* Added support for discovering "alternatives" that are implemented with symlinks.
  This feature will report whichever package supplied the linked-to file.

## 0.2.0

* Added license and project URL metadata.
* Added test suite to source distribution.

## 0.1.0

* Initial release.
