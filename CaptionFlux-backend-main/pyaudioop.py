"""
Shim module to provide a top-level `pyaudioop` symbol.

Some versions of pydub expect a top-level `pyaudioop` module while the
packaged implementation may live inside the `pydub` package. This file
re-exports the implementation from `pydub.pyaudioop` so `import pyaudioop`
works without installing a separate package.

This is a compatibility shim and safe to remove if pydub installs a
top-level `pyaudioop` in the environment.
"""

from pydub.pyaudioop import *  # noqa: F401,F403
