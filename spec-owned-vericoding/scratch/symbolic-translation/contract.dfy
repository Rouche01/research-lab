// AUTO-GENERATED FROM RELAY OS SYMBOLIC TRANSLATOR
// App: CommunityEngager | Stage: filter_actionable_candidates
// Permissions Required: ['community.reddit.write']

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
