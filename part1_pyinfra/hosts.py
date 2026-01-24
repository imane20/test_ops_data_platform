# pyinfra 3.x: only ONE @local target is allowed per run.
# We keep the take-home "server1/server2" intent via groups that both map to @local.

hosts = ["@local"]

server1 = hosts
server2 = hosts
