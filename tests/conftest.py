import json

import pytest

from musiceditor.demo import make_demo
from musiceditor.session import render


@pytest.fixture
def manifest(tmp_path):
    return make_demo(tmp_path / "source")


@pytest.fixture(scope="session")
def listening_session(tmp_path_factory):
    work = tmp_path_factory.mktemp("listening")
    page = render(make_demo(work / "source"), work / "output")
    return page.parent, json.loads((page.parent / "report.json").read_text())
