# {{ project_name }}

{% if badges %}
{{ badges }}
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

{% if contribution %}
## Contributing

{{ contribution }}
{% endif %}

## License

{{ license }}
