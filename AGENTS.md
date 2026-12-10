# Working in AI Engineering Lab

- Read the targeted experiment's README and protocol first. Work inside the repository and keep changes local unless the owner requests publication.
- Use synthetic inputs. Keep raw model responses, local settings, credentials and machine paths out of version control.
- On the shared host, run builds and tests only in isolated containers. Use at most 4 CPU cores and 8 GB RAM in total. Serialize workloads. Never mount Docker's socket, unrelated directories or credentials into tests. Publish no ports. Leave existing services, networks, volumes, global packages and configuration alone. Never run Docker system prune.
- Use the experiment's own validation command. Record what actually ran, including failures. Never spend money or launch live model runs without explicit approval.
- Keep dependencies and automation local to each experiment. Preserve published evidence, assign the next three-digit ID and follow docs/adding-an-experiment.md. Use professional English.
