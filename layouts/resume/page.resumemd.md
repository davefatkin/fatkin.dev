{{- $r := partial "resume/data.html" . -}}
{{- $blocks := slice (printf "# %s" $r.name) -}}
{{- with $r.headline }}{{ $blocks = $blocks | append . }}{{ end -}}
{{- $contact := slice -}}
{{- range $r.contact -}}
  {{- if .url }}{{ $contact = $contact | append (printf "[%s](%s)" .text .url) }}{{ else }}{{ $contact = $contact | append .text }}{{ end -}}
{{- end -}}
{{- with $contact }}{{ $blocks = $blocks | append (delimit . " · ") }}{{ end -}}
{{- range $r.sections -}}
  {{- $blocks = $blocks | append (printf "## %s" .title) -}}
  {{- with .html }}{{ $blocks = $blocks | append (partial "resume/to-markdown.html" .) }}{{ end -}}
  {{- range .items -}}
    {{- $heading := .heading -}}
    {{- with .url }}{{ $heading = printf "[%s](%s)" $heading . }}{{ end -}}
    {{- $blocks = $blocks | append (printf "### %s" $heading) -}}
    {{- with .location }}{{ $blocks = $blocks | append . }}{{ end -}}
    {{- with partial "resume/md-line.html" . }}{{ $blocks = $blocks | append . }}{{ end -}}
    {{- with .html }}{{ $blocks = $blocks | append (partial "resume/to-markdown.html" .) }}{{ end -}}
    {{- with .keywords }}{{ $blocks = $blocks | append (delimit . ", ") }}{{ end -}}
    {{- range .roles -}}
      {{- with partial "resume/md-line.html" . }}{{ $blocks = $blocks | append . }}{{ end -}}
      {{- with .html }}{{ $blocks = $blocks | append (partial "resume/to-markdown.html" .) }}{{ end -}}
    {{- end -}}
  {{- end -}}
{{- end -}}
{{- $footer := .Permalink -}}
{{- with .Params.updated }}{{ $footer = printf "Updated %s · %s" ((time.AsTime .).Format "January 2006") $footer }}{{ end -}}
{{- $blocks = $blocks | append $footer -}}
{{ delimit $blocks "\n\n" }}
