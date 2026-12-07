This [Code Ocean](https://codeocean.com) Compute Capsule will allow you to reproduce the results published by the author on your local machine<sup>1</sup>. Follow the instructions below, or consult [our knowledge base](https://help.codeocean.com/user-manual/sharing-and-finding-published-capsules/exporting-capsules-and-reproducing-results-on-your-local-machine) for more information. Don't hesitate to reach out to [Support](mailto:support@codeocean.com) if you have any questions.

<sup>1</sup> You may need access to additional hardware and/or software licenses.

# Prerequisites

- [Docker Community Edition (CE)](https://www.docker.com/community-edition)
- MATLAB/MOSEK/Stata licenses where applicable

# Instructions

## The computational environment (Docker image)

This capsule is private and uses the base environment (without any customization). The base environment is available on Code Ocean's Docker registry:
`registry.codeocean.com/codeocean/py-r:python3.12.8-R4.4.2-JupyterLab4.3.5-RStudiorstudio-server-2024.12.1-563-ubuntu22.04`

## Running the capsule to reproduce the results

In your terminal, navigate to the folder where you've extracted the capsule and execute the following command, adjusting parameters as needed:
```shell
docker run --platform linux/amd64 --rm \
  --workdir /code \
  --volume "$PWD/data":/data \
  --volume "$PWD/code":/code \
  --volume "$PWD/results":/results \
  registry.codeocean.com/codeocean/py-r:python3.12.8-R4.4.2-JupyterLab4.3.5-RStudiorstudio-server-2024.12.1-563-ubuntu22.04 bash run
```


# Capsule reproducibility metadata (revision 2)

| Item | Value |
|---|---|
| Name and version | WAD-18 capsule, revision 2 (ledger sequence 45). The published Code Ocean DOI 10.24433/CO.6352454.v1 is version 1 and predates all fixes. |
| Languages | C99 (library, tests; the core uses no heap), Python 3 (audit kit; run with 3.12.3), POSIX shell and make |
| Compiler and flags | gcc 13.3.0; `-std=c99 -Wall -Wextra -pedantic -Werror -fno-fast-math`; gates and oracle drivers at `-O0`, `-O2`, `-O3`; a 12-configuration sweep and an ASan+UBSan build are in the kit |
| Source-set hash | `fb9db3e0a672a33eb068ca43ff641fb87125341adce0e47491dac1250a762fe9` (`cd code && sh tools/srchash.sh`) |
| Ledger head | `269d02f5d00bf12e1b4b86eae9ea07891c4e7e696d7d56f10ac42ee4c0c82ee1` (`tail -n1 code/ledger.jsonl \| sha256sum`) |
| File hashes | `MANIFEST.sha256` (`sha256sum -c MANIFEST.sha256` from the capsule root). The hash of the zip archive cannot be stored inside it; it is stated in the paper. |
| Build and run | `cd code && make verify` (build, gates, ledger check; about 47 s); `make gates`; `make seal` (appends a ledger entry). Kit: `bash code/adversarial_kit/run_all.sh <dir containing code/>` (the 30 timing runs alone take about 24 minutes). |
| License | MIT |
| Measured on | Ubuntu 24.04.5 LTS, x86_64, 1 vCPU Intel Xeon 2.30 GHz (KVM) |
| Not covered | Other compilers and architectures; MemorySanitizer (no clang on the measurement host); the Code Ocean image listed above, which was not used for any reported measurement. |
| Environment record | `bash code/run` (the Code Ocean entry point) prints the compiler, OS, CPU, Python version, source-set hash, ledger head and total `make verify` wall time before and after the pipeline, so any run documents where it ran. |
