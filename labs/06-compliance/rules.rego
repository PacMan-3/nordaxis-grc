package nordaxis
import rego.v1

required := {"encrypted", "audit_logging", "private", "replicated", "owner"}

violations contains item if {
  some asset in input
  some field in required
  object.get(asset, field, false) != true
  item := sprintf("%s/%s", [asset.id, field])
}

allow if {
  is_array(input)
  count(input) > 0
  every asset in input { is_string(asset.id) }
  count(violations) == 0
}
