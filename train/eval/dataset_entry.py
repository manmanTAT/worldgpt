"""Dataset-specific wrappers around the existing evaluation pipeline."""
import sys

def run(dataset, stage):
    if any(arg == flag or arg.startswith(flag + '=') for arg in sys.argv[1:]
           for flag in ('--datasets', '--stage')):
        raise SystemExit('This entry point fixes the dataset and stage.')
    from eval import main
    sys.argv.extend(['--datasets', dataset, '--stage', stage])
    main()
