"""Errors that stop everything: the user's mistake, said in one plain sentence."""


class DataFileError(Exception):
    """The file is missing or has the wrong columns. Nothing can be read from it."""
