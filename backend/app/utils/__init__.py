"""Utility package.

Concrete utilities are imported from their modules. Keeping this package
initializer side-effect free lets lightweight services (such as paper trading)
start without loading the LLM stack.
"""
