# syntax=docker/dockerfile:1

# ---- builder ---------------------------------------------------------------
FROM python:3.12-slim AS builder

WORKDIR /build

COPY pyproject.toml requirements.txt ./
COPY src ./src

RUN pip install --upgrade pip build && \
    pip wheel --wheel-dir /wheels .

# ---- runtime ----------------------------------------------------------------
FROM python:3.12-slim AS runtime

# The oc CLI is expected to be mounted/installed separately in most CI
# runners; this image packages the ocauto Python client only.
RUN groupadd --gid 1000 ocauto && \
    useradd --uid 1000 --gid ocauto --shell /usr/sbin/nologin --create-home ocauto

WORKDIR /home/ocauto

COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir /wheels/*.whl && rm -rf /wheels

USER ocauto

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD ["ocauto", "--help"]

ENTRYPOINT ["ocauto"]
CMD ["--help"]
