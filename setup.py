"""Compatibility shim: lets pip fall back to setup.py develop with setuptools older than 64."""
from setuptools import setup

setup()
