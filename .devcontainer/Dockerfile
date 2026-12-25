FROM ghcr.io/astral-sh/uv:python3.15-trixie

ARG USERNAME=vscode
ARG USER_UID=1000
ARG USER_GID=$USER_UID

RUN groupadd --gid $USER_GID $USERNAME
RUN useradd --uid $USER_UID --gid $USER_GID -m -s /bin/bash $USERNAME
RUN apt-get update && apt-get install -y --no-install-recommends sudo
RUN echo "$USERNAME ALL=(root) NOPASSWD:ALL" > /etc/sudoers.d/$USERNAME
RUN chmod 0440 /etc/sudoers.d/$USERNAME
RUN rm -rf /var/lib/apt/lists/*

RUN uv tool install --with ipykernel jupyterlab

RUN mkdir -p /home/vscode/.claude
RUN chown -R vscode:vscode /home/vscode/.claude

RUN mkdir -p /home/vscode/hdbeeprice
RUN chown -R vscode:vscode /home/vscode/hdbeeprice

USER $USERNAME
