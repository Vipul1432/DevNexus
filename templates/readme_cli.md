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

A command-line tool for {{ cli_purpose }}.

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

### Basic

{{ usage }}

{% if cli_options %}
### Options

{{ cli_options }}
{% endif %}

{% if examples %}
### Examples

{{ examples }}
{% endif %}

{% if contribution %}
## Contributing

{{ contribution }}
{% endif %}

## License

{{ license }}
