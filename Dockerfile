# ROS 2 Jazzy + the locked Python environment, so a clone builds and tests in one go:
#   docker build -t yuhou .
#   docker run --rm yuhou                     # colcon test + make test
FROM ros:jazzy-ros-base
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /uvx /bin/
ENV DEBIAN_FRONTEND=noninteractive UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
RUN apt-get update && apt-get install -y --no-install-recommends make libgl1 libegl1 libosmesa6 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /ws
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --python /usr/bin/python3.12
COPY . .
RUN apt-get update && rosdep update && rosdep install --from-paths software/ros2/src --ignore-src -y \
    && rm -rf /var/lib/apt/lists/* \
    && . /opt/ros/jazzy/setup.sh && colcon build --symlink-install --event-handlers console_direct-
ENV MUJOCO_GL=egl
CMD ["bash", "-c", ". /opt/ros/jazzy/setup.sh && . install/setup.sh && colcon test --return-code-on-test-failure \
     --event-handlers console_direct- && env -u PYTHONPATH make test"]
