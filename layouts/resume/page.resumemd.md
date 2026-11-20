# {{ site.Title }}
{{ with .Params.updated }}
Updated {{ (time.AsTime .).Format "January 2006" }}
{{ end }}
{{ .Permalink }}
