# {{ project_name }}

{% if badges %}
{{ badges }}
{% endif %}

{% if table_of_contents %}
## Table of Contents

{{ table_of_contents }}
{% endif %}

## Description

{{ description }}

{% if tech_stack %}
## Tech Stack

{{ tech_stack }}
{% endif %}

## Features

{% for feature in features %}
- {{ feature }}
{% endfor %}

## Installation

{{ installation }}

## Usage

{{ usage }}

{% if screenshots %}
## Screenshots

{{ screenshots }}
{% endif %}

{% if roadmap %}
## Roadmap

{{ roadmap }}
{% endif %}

{% if changelog %}
## Changelog

{{ changelog }}
{% endif %}

{% if contribution %}
## Contributing

{{ contribution }}
{% endif %}

{% if code_of_conduct %}
## Code of Conduct

{{ code_of_conduct }}
{% endif %}

{% if security %}
## Security

{{ security }}
{% endif %}

## License

{{ license }}
