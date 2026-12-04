"""Small orchestration/plot checks; full-size shared/process checks run separately."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
    with tempfile.TemporaryDirectory() as temp:
        env["MPLCONFIGDIR"] = str(Path(temp) / "matplotlib")
        env["XDG_CACHE_HOME"] = str(Path(temp) / "cache")
        root = Path(temp) / "preview"
        subprocess.run([sys.executable, "-m", "calculations.final_strong_scaling",
                        "--local-preview", "--methods", "threads",
                        "--thread-workers", "1", "2", "--scenarios", "1031",
                        "--batch-size", "128", "--assets", "7", "--output", str(root)],
                       env=env, check=True, stdout=subprocess.DEVNULL)
        plot = [sys.executable, "-m", "calculations.plot_final_scaling", str(root)]
        subprocess.run(plot, env=env, check=True, stdout=subprocess.DEVNULL)
        assert (root / "figures/strong_scaling.png").is_file()
        assert (root / "figures/strong_scaling.pdf").is_file()
        metadata = json.loads((root / "metadata.json").read_text())
        assert metadata["status"] == "completed"
        assert len(metadata["expected_configurations"]) == 3
        path = root / "timings.csv"
        original = path.read_text()
        rows = list(csv.DictReader(original.splitlines()))
        assert len(rows) == 15 and all(r["correct"] == "True" for r in rows)
        def write_and_reject(changed):
            with path.open("w", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(changed)
            result = subprocess.run(plot, env=env, capture_output=True, text=True)
            assert result.returncode != 0, "Invalid evidence was accepted"
        write_and_reject(rows[:-1])
        write_and_reject(rows + [rows[0]])
        for field, value in [("elapsed_seconds", "nan"), ("correct", "False"),
                             ("slurm_job_id", "another-job"), ("node", "another-node"),
                             ("result_digest", "different"), ("repetition", "99")]:
            changed = [dict(r) for r in rows]
            changed[0][field] = value
            write_and_reject(changed)
        path.write_text(original)
        metadata["slurm_restart_count"] = 1
        (root / "metadata.json").write_text(json.dumps(metadata))
        assert subprocess.run(plot, env=env, capture_output=True).returncode != 0
    print("PASS: 15 correct small sequential/thread runs; figures; incomplete, duplicate, "
          "nonfinite, incorrect, mixed-allocation and restarted evidence rejected.")
    print("Run check_parallel and check_shared on the cluster before the final batch.")


if __name__ == "__main__":
    main()

