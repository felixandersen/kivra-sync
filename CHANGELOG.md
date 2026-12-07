# [2.0.0](https://github.com/felixandersen/kivra-sync/compare/v1.1.2...v2.0.0) (2026-12-07)


* Add terminal BankID QR interaction provider ([#6](https://github.com/felixandersen/kivra-sync/issues/6)) ([63b2893](https://github.com/felixandersen/kivra-sync/commit/63b2893c7c3261fc39925652deb0ed9e1a6e905b))


### Bug Fixes

* Retry rate-limited requests and report failed downloads ([5a9eac6](https://github.com/felixandersen/kivra-sync/commit/5a9eac6c9e74bd688c5ed879f57293970f57c4ad))


### Features

* Add terminal BankID QR interaction provider. Change done in commit 63b2893c7c3261fc39925652deb0ed9e1a6e905b ([780ef3f](https://github.com/felixandersen/kivra-sync/commit/780ef3f73044f8ac50b3cf4fb07fd80421377b54))


### BREAKING CHANGES

* terminal is now the default interaction provider and
requires an interactive terminal. Headless runs (cron, systemd, Docker
without -it) must pass --interaction-provider web or ntfy.

## [1.1.2](https://github.com/felixandersen/kivra-sync/compare/v1.1.1...v1.1.2) (2026-06-22)


### Bug Fixes

* Refresh animated BankID QR on each poll (fixes RFA17 'QR code is invalid') ([#4](https://github.com/felixandersen/kivra-sync/issues/4)) ([57513c3](https://github.com/felixandersen/kivra-sync/commit/57513c369509e00ab520a11d86603871afa1db46))

## [1.1.1](https://github.com/felixandersen/kivra-sync/compare/v1.1.0...v1.1.1) (2025-10-27)


### Bug Fixes

* GraphQL attribute experimentalContents renamed to contents ([21c25a8](https://github.com/felixandersen/kivra-sync/commit/21c25a85715f659d164b9bca0286dcb9ead5ed1c))

# [1.1.0](https://github.com/felixandersen/kivra-sync/compare/v1.0.0...v1.1.0) (2025-09-12)


### Features

* add flake.nix + adjustments to run with Nix ([#3](https://github.com/felixandersen/kivra-sync/issues/3)) ([5612a40](https://github.com/felixandersen/kivra-sync/commit/5612a404ab2f840ee427c96c2e6b914bf70a2c44))

# 1.0.0 (2025-08-27)


### Features

* new web provider ([#2](https://github.com/felixandersen/kivra-sync/issues/2)) ([ec971c2](https://github.com/felixandersen/kivra-sync/commit/ec971c2b897ed6dcf4ae09f44521aded54f60773))
* requirements.txt for dependency tracking ([2192e4b](https://github.com/felixandersen/kivra-sync/commit/2192e4b32616ee4959470f8147816288e57ae724))
