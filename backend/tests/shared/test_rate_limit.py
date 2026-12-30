import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from shared.application.exceptions import TooManyRequests
from shared.presentation.rate_limit import RateLimit


def test_only_the_busy_host_is_limited():
    app = FastAPI()
    app.get("/", dependencies=[Depends(RateLimit(2, seconds=10**9))])(lambda: None)
    alpha, beta = (TestClient(app, base_url=f"http://{host}") for host in ("alpha.test", "beta.test"))
    assert [alpha.get("/").status_code for _ in range(2)] == [200, 200]
    with pytest.raises(TooManyRequests):
        alpha.get("/")
    assert beta.get("/").status_code == 200
