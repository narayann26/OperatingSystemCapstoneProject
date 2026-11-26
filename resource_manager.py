from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional


@dataclass
class ResourceManager:
    resource_names: List[str]
    total: List[int]
    processes: List[str]
    allocation: Dict[str, List[int]]
    max_need: Dict[str, List[int]]
    logs: List[str] = field(default_factory=list)

    def __post_init__(self):
        self.num_res = len(self.resource_names)
        self.available = self._compute_available()
        self._log("System initialized with resources: " + self._format_res_map(self.total))

    def _format_res_map(self, vec: List[int]) -> str:
        return ", ".join(f"{name}={val}" for name, val in zip(self.resource_names, vec))

    def _log(self, msg: str):
        self.logs.append(msg)

    def _compute_available(self) -> List[int]:
        avail = list(self.total)
        for p in self.processes:
            for j in range(self.num_res):
                avail[j] -= self.allocation[p][j]
        return avail

    def get_need(self) -> Dict[str, List[int]]:
        need = {}
        for p in self.processes:
            need[p] = [
                self.max_need[p][j] - self.allocation[p][j]
                for j in range(self.num_res)
            ]
        return need

    def check_safety(
        self,
        custom_alloc: Optional[Dict[str, List[int]]] = None,
        custom_avail: Optional[List[int]] = None,
    ) -> Tuple[bool, List[str]]:
        """Banker's Safety Algorithm: returns (is_safe, safe_sequence)."""
        alloc = {p: list(v) for p, v in (custom_alloc or self.allocation).items()}
        avail = list(custom_avail if custom_avail is not None else self.available)
        need = {
            p: [self.max_need[p][j] - alloc[p][j] for j in range(self.num_res)]
            for p in self.processes
        }

        finish = {p: False for p in self.processes}
        work = list(avail)
        safe_seq: List[str] = []

        while len(safe_seq) < len(self.processes):
            progressed = False
            for p in self.processes:
                if not finish[p]:
                    if all(need[p][j] <= work[j] for j in range(self.num_res)):
                        for j in range(self.num_res):
                            work[j] += alloc[p][j]
                        finish[p] = True
                        safe_seq.append(p)
                        progressed = True
            if not progressed:
                return False, []

        return True, safe_seq

    def request_resources(
        self,
        process: str,
        req: List[int],
        prevent_hold_and_wait: bool = False,
    ) -> Tuple[bool, str, List[str]]:
        
        if process not in self.processes:
            return False, f"Unknown process '{process}'.", []

        if len(req) != self.num_res or any(x < 0 for x in req):
            return False, "Invalid request vector.", []

        if all(x == 0 for x in req):
            is_safe, seq = self.check_safety()
            msg = f"{process} made a zero request. Current state is {'SAFE' if is_safe else 'UNSAFE'}."
            self._log(msg)
            return True, msg, seq

        # Optional Deadlock Prevention rule: no new request while already holding resources
        if prevent_hold_and_wait and any(self.allocation[process][j] > 0 for j in range(self.num_res)):
            msg = (
                f"DEADLOCK PREVENTION BLOCK: {process} already holds resources "
                f"({self._format_res_map(self.allocation[process])}). "
                "Hold-and-Wait prevention mode blocks additional requests while holding resources."
            )
            self._log(msg)
            return False, msg, []

        need = self.get_need()[process]

        # Step 1: Check Request <= Need
        if any(req[j] > need[j] for j in range(self.num_res)):
            msg = (
                f"DENIED: {process} requested ({self._format_res_map(req)}), "
                f"which exceeds its remaining Need ({self._format_res_map(need)})."
            )
            self._log(msg)
            return False, msg, []

        # Step 2: Check Request <= Available
        if any(req[j] > self.available[j] for j in range(self.num_res)):
            msg = (
                f"WAIT / UNAVAILABLE: {process} requested ({self._format_res_map(req)}), "
                f"but Available is ({self._format_res_map(self.available)})."
            )
            self._log(msg)
            return False, msg, []

        # Step 3: Pretend allocation & check safety (Deadlock Avoidance)
        temp_alloc = {p: list(v) for p, v in self.allocation.items()}
        temp_avail = list(self.available)

        for j in range(self.num_res):
            temp_avail[j] -= req[j]
            temp_alloc[process][j] += req[j]

        is_safe, safe_seq = self.check_safety(custom_alloc=temp_alloc, custom_avail=temp_avail)

        if is_safe:
            self.allocation = temp_alloc
            self.available = temp_avail
            seq_str = " -> ".join(safe_seq)
            msg = (
                f"GRANTED: {process} received ({self._format_res_map(req)}). "
                f"System is SAFE. Safe Sequence: {seq_str}"
            )
            self._log(msg)
            return True, msg, safe_seq
        else:
            # Rollback automatically
            msg = (
                f"DEADLOCK WARNING (ROLLED BACK): Granting ({self._format_res_map(req)}) "
                f"to {process} would push the system into an UNSAFE state with no valid safe sequence. "
                "Request denied to avoid deadlock."
            )
            self._log(msg)
            return False, msg, []

    def release_resources(self, process: str, rel: List[int]) -> Tuple[bool, str]:
        """Releases allocated resources held by `process` back to Available."""
        if process not in self.processes:
            return False, f"Unknown process '{process}'."

        if len(rel) != self.num_res or any(x < 0 for x in rel):
            return False, "Invalid release vector."

        if any(rel[j] > self.allocation[process][j] for j in range(self.num_res)):
            msg = (
                f"RELEASE FAILED: {process} tried to release ({self._format_res_map(rel)}), "
                f"more than currently allocated ({self._format_res_map(self.allocation[process])})."
            )
            self._log(msg)
            return False, msg

        for j in range(self.num_res):
            self.allocation[process][j] -= rel[j]
            self.available[j] += rel[j]

        msg = f"RELEASED: {process} freed ({self._format_res_map(rel)}). Updated Available: {self._format_res_map(self.available)}."
        self._log(msg)
        return True, msg


def create_sample_manager() -> ResourceManager:
    """Default example: Printer=2, Scanner=1, Disk=3 with P1, P2, P3."""
    resources = ["Printer", "Scanner", "Disk"]
    total = [2, 1, 3]
    processes = ["P1", "P2", "P3"]
    allocation = {
        "P1": [1, 0, 0],
        "P2": [0, 0, 1],
        "P3": [0, 0, 1],
    }
    max_need = {
        "P1": [2, 1, 1],
        "P2": [1, 1, 2],
        "P3": [1, 0, 3],
    }
    return ResourceManager(
        resource_names=resources,
        total=total,
        processes=processes,
        allocation=allocation,
        max_need=max_need,
    )