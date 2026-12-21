# Moves the "owner" security-group rules (SSH, app, Grafana, Prometheus, Jenkins)
# to this computer's current public IP. GitHub webhook rules are not touched.
# Needed because the owner's internet connection changes public IP.
$ErrorActionPreference = 'Stop'
$cfg = Get-Content "$PSScriptRoot\..\infra\aws-resources.json" | ConvertFrom-Json
$r = $cfg.region; $sg = $cfg.sg
$ip = (Invoke-RestMethod https://checkip.amazonaws.com).Trim() + '/32'
$rules = aws ec2 describe-security-group-rules --region $r --filters "Name=group-id,Values=$sg" --output json | ConvertFrom-Json
$owner = $rules.SecurityGroupRules | Where-Object { -not $_.IsEgress -and $_.Description -like '* owner' }
if (($owner | Where-Object { $_.CidrIpv4 -ne $ip }).Count -eq 0 -and $owner.Count -ge 5) { "Rules already use the current IP"; exit 0 }
if ($owner) { aws ec2 revoke-security-group-ingress --region $r --group-id $sg --security-group-rule-ids @($owner.SecurityGroupRuleId) | Out-Null }
$perm = @(
  @{IpProtocol='tcp';FromPort=22;ToPort=22;IpRanges=@(@{CidrIp=$ip;Description='SSH owner'})},
  @{IpProtocol='tcp';FromPort=80;ToPort=80;IpRanges=@(@{CidrIp=$ip;Description='App owner'})},
  @{IpProtocol='tcp';FromPort=3000;ToPort=3000;IpRanges=@(@{CidrIp=$ip;Description='Grafana owner'})},
  @{IpProtocol='tcp';FromPort=9090;ToPort=9090;IpRanges=@(@{CidrIp=$ip;Description='Prometheus owner'})},
  @{IpProtocol='tcp';FromPort=8080;ToPort=8080;IpRanges=@(@{CidrIp=$ip;Description='Jenkins owner'})}
)
$pf = Join-Path $env:TEMP 'sgperm-owner.json'
[IO.File]::WriteAllText($pf, (ConvertTo-Json $perm -Depth 5))
aws ec2 authorize-security-group-ingress --region $r --group-id $sg --ip-permissions "file://$pf" | Out-Null
"Owner rules now allow only the current IP (ports 22, 80, 3000, 9090, 8080)"
