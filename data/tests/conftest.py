import json
import os
import shutil
import subprocess
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.schema import CreateSchema, DropSchema

from scraper.hostelworld import API_PATH, Hostelworld
from scraper.storage import Store, database_url


@pytest.fixture(scope="session")
def migrated_engine(tmp_path_factory):
    schema = "scraper_test_" + uuid4().hex
    url = database_url()
    admin = create_engine(url)
    with admin.begin() as connection:
        connection.execute(CreateSchema(schema))
    engine = create_engine(url, connect_args={"options": f"-csearch_path={schema}"})
    backend = Path(__file__).resolve().parents[2] / "backend" / "leap-stay"
    build = tmp_path_factory.mktemp("backend")
    for name in ("src", ".mvn"):
        shutil.copytree(backend / name, build / name)
    for name in ("pom.xml", "mvnw"):
        shutil.copy2(backend / name, build / name)
    jdbc = f"jdbc:postgresql://{url.host}:{url.port or 5432}/{url.database}?currentSchema={schema}"
    environment = {
        **os.environ,
        "SPRING_DATASOURCE_URL": jdbc,
        "SPRING_DATASOURCE_USERNAME": url.username or "",
        "SPRING_DATASOURCE_PASSWORD": url.password or "",
    }
    try:
        result = subprocess.run(
            [
                str(build / "mvnw"),
                "-q",
                "spring-boot:run",
                "-Dspring-boot.run.jvmArguments=-Dspring.devtools.restart.enabled=false",
                (
                    "-Dspring-boot.run.arguments=--spring.main.web-application-type=none "
                    f"--spring.flyway.default-schema={schema}"
                ),
            ],
            cwd=build,
            env=environment,
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
        assert result.returncode == 0, (result.stdout + result.stderr)[-8000:]
        yield engine
    finally:
        engine.dispose()
        with admin.begin() as connection:
            connection.execute(DropSchema(schema, cascade=True))
        admin.dispose()


@pytest.fixture
def store(migrated_engine):
    result = Store(migrated_engine)
    with migrated_engine.begin() as connection:
        connection.execute(result.observations.delete())
    return result


@pytest.fixture
def fixture_provider():
    instances = []

    def create(mode="success"):
        provider = Hostelworld()
        context = provider.start()
        requests = []
        instances.append(provider)

        def route_request(route):
            url = urlsplit(route.request.url)
            query = parse_qs(url.query)
            requests.append(url.path)
            if API_PATH in url.path:
                if mode == "blocked":
                    route.fulfill(status=403, body="Access denied")
                    return
                if "/cities/" in url.path:
                    properties = [
                        {
                            "id": index,
                            "name": f"Hostel {index}",
                            "lowestDormPricePerNight": {
                                "value": str(index),
                                "currency": "EUR",
                            },
                        }
                        for index in range(7, 0, -1)
                    ]
                    if mode == "empty":
                        properties = []
                    data = {
                        "properties": properties,
                        "pagination": {
                            "next": "next-page" if mode == "partial" else "",
                            "numberOfPages": 2 if mode == "partial" else 1,
                            "totalNumberOfItems": len(properties),
                        },
                    }
                    if mode == "paginated":
                        second_page = query.get("page") == ["2"]
                        data["properties"] = properties[4:] if second_page else properties[:4]
                        data["pagination"]["numberOfPages"] = 2
                        if not second_page:
                            query["page"] = ["2"]
                            data["pagination"]["next"] = (
                                "https://prod.apigee.hostelworld.com"
                                + url.path
                                + "?"
                                + urlencode(query, doseq=True)
                            )
                    if mode == "malformed":
                        data = {"unrecognized": True}
                route.fulfill(content_type="application/json", body=json.dumps(data))
                return
            if url.path.startswith("/hostels/"):
                html = '<a href="/pwa/s?id=3871&city=Porto&country=Portugal&type=city">Map</a>'
            else:
                arrival = query["from"][0]
                endpoint = (
                    "cities/3871/properties/"
                    if url.path == "/pwa/s"
                    else "properties/" + url.path.rsplit("/", 1)[1] + "/availability/"
                )
                api = "https://prod.apigee.hostelworld.com" + API_PATH + endpoint
                html = (
                    '<div class="room-card">Dorm Beds</div>'
                    "<p>City tax EUR 3 per night, payable locally. Taxes Not Included</p>"
                    f'<script>fetch("{api}?date-start={arrival}&num-nights=3&guests=1")</script>'
                )
            route.fulfill(content_type="text/html", body=html)

        context.route("**/*", route_request)
        return provider, requests

    yield create
    for provider in instances:
        provider.__exit__()
