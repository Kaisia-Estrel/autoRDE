{
  description = "Automatic BIR RDE";
  inputs = {

    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    pyproject-nix.url = "github:pyproject-nix/pyproject.nix";
    pyproject-nix.inputs.nixpkgs.follows = "nixpkgs";
  };

  outputs =
    { nixpkgs, pyproject-nix, ... }:
    let
      inherit (nixpkgs) lib;
      forAllSystems = lib.genAttrs lib.systems.flakeExposed;

      project = pyproject-nix.lib.project.loadPyproject {
        projectRoot = ./.;
      };

      pythonAttr = "python3";
    in
    {
      devShells = forAllSystems (system: {
        default =
          let
            pkgs = nixpkgs.legacyPackages.${system};
            python = pkgs.${pythonAttr};
            pythonEnv = python.withPackages (
              ps:
              project.renderers.withPackages { inherit python; } ps
              ++ [
                ps.python-lsp-server
                ps.pyside6
              ]
            );

            qtEnv =
              with pkgs.qt6;
              env "qt-custom-${qtbase.version}" [
                qtdeclarative
              ];
          in
          pkgs.mkShell {
            shellHook = ''
              export PATH=$PATH:${pkgs.qt6.qtbase}/libexec
            '';
            packages = [
              pythonEnv
              pkgs.qt6.qtbase
              qtEnv
              pkgs.libglvnd
              pkgs.qtcreator
            ];
          };
      });

      packages = forAllSystems (
        system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
          python = pkgs.${pythonAttr};
        in
        {
          default = python.pkgs.buildPythonPackage (project.renderers.buildPythonPackage { inherit python; });
        }
      );
    };
}
