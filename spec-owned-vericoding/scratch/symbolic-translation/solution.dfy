datatype Status = Proposed | Postable | Rejected

type CandidateScore = x: int | 0 <= x <= 5

datatype CommunityCandidate = CommunityCandidate(
  rulesOk: bool,
  score: CandidateScore,
  status: Status
)

method FilterActionableCandidates(candidates: array<CommunityCandidate>) returns (count: int)
  requires candidates.Length > 0
  ensures 0 <= count <= candidates.Length
  ensures forall i :: 0 <= i < candidates.Length ==> (candidates[i].rulesOk && candidates[i].score >= 4 ==> count >= 1)
{
  count := 0;
  var found := false;
  var i := 0;
  while i < candidates.Length
    invariant 0 <= i <= candidates.Length
    invariant 0 <= count <= i
    invariant found ==> count >= 1
    invariant forall j :: 0 <= j < i ==> (candidates[j].rulesOk && candidates[j].score >= 4 ==> found)
    decreases candidates.Length - i
  {
    if candidates[i].rulesOk && candidates[i].score >= 4 {
      count := count + 1;
      found := true;
    }
    i := i + 1;
  }
  if !found {
    count := 0;
  }
}