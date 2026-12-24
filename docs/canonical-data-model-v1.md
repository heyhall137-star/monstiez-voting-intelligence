# Canonical Data Model v1
## Monstiez Voting Intelligence and Monitoring System

**Status:** Draft — validated against initial Mnet Plus, Muniverse, and Higher Fan API samples.

## 1. Purpose

The canonical data model provides a shared structure for collecting, connecting, comparing, and analyzing voting information from multiple platforms.

Different platforms may use different API structures, identifiers, terminology, and voting mechanics. The system must normalize their data without losing the original information.

### Core principles

1. One reusable collection and normalization architecture for all platforms.
2. Platform-specific behavior should primarily be configuration-driven.
3. Preserve original API responses and unknown fields.
4. Never assume two campaigns are identical based only on their names.
5. Preserve historical observations instead of overwriting them.
6. Distinguish global campaign information from account-specific information.
7. Keep different metrics and voting currencies separate.
8. Record where every piece of information came from.

---

## 2. Conceptual hierarchy

### Event
An overarching award, competition, or music program.

Example: MAMA 2026.

### Campaign
A specific voting objective or category within an event.

Example: Best New Artist.

A campaign may exist without a known parent event.

### Campaign Source
A particular implementation of a campaign on a platform.

Example: Best New Artist voting on Mnet Plus and another voting application.

One canonical campaign can have multiple campaign sources.

The relationship is:

Event → Campaign → Campaign Source → Platform.

---

## 3. Core entities

### 3.1 Platforms

Represents an application, website, or service being monitored.

Fields:
- platform_id
- name
- platform_type
- base_url
- official_url
- enabled
- authentication_type
- configuration_version

Examples: Mnet Plus, Muniverse, Higher Fan.

A platform is not necessarily the same thing as an event organizer, broadcaster, sponsor, or reward provider.

### 3.2 Events

Represents the overarching competition or award.

Fields:
- event_id
- name
- description
- organizer
- event_type
- edition
- official_url
- country
- status

### 3.3 Campaigns

Represents one specific voting objective.

Fields:
- campaign_id
- event_id (optional)
- name
- description
- category
- campaign_type
- status
- start_at
- end_at
- result_at
- timezone
- result_status

Campaign type and status must be distinguishable. For example, a campaign can be a ranking vote while its current status is ongoing.

### 3.4 Campaign Sources

Connects a canonical campaign to its platform implementation.

Fields:
- campaign_source_id
- campaign_id
- platform_id
- source_name
- source_url
- source_status
- first_seen_at
- last_seen_at

A campaign source may have multiple identifiers.

Preserve identifiers as separate records:

- identifier_id
- campaign_source_id
- identifier_type
- identifier_value
- identifier_purpose
- source_endpoint

Examples of Mnet identifiers:
- Vote-tab card ID
- Voting template ID
- Vote ID

Never assume these identifiers are interchangeable.

### 3.5 Artists and Candidates

**Artists** represent canonical identities such as groups, solo artists, or individuals.

Fields:
- artist_id
- canonical_name
- artist_type
- agency
- official_url

Artist aliases should be maintained separately or as a structured collection.

**Campaign Candidates** represent the actual options participating in a campaign.

Fields:
- campaign_candidate_id
- campaign_id
- artist_id (optional)
- original_name
- candidate_type
- status
- first_seen_at
- last_seen_at

**Candidate Source Identifiers** preserve platform-specific candidate IDs and names.

An option must not automatically be matched to an artist solely because its displayed name looks similar.

Unresolved identities remain valid candidates.

---

## 4. Voting mechanics and rules

### 4.1 Voting Rules

Rules belong to a campaign source because different platforms may implement different voting mechanics for the same campaign.

Fields:
- voting_rule_id
- campaign_source_id
- rule_type
- limit_type
- limit_count
- is_unlimited
- currency_type
- cost_per_participation
- eligibility
- reset_period
- additional_conditions
- effective_from
- effective_until
- original_rule_data
- source_record_id
- observed_at

Examples:
- Unlimited participation.
- Maximum 10 votes per day.
- Three platform points per participation.
- Participation restricted by region.

Important:
- Missing values must remain unknown/null, not zero.
- Different currencies must not be combined.
- A missing cost does not prove that voting is free.
- Account-specific remaining participation counts must not be interpreted as global campaign rules.
- Rule changes must create historical versions.

### 4.2 Campaign Rewards

Represents benefits promised to winning candidates.

Fields:
- reward_id
- campaign_source_id
- reward_name
- reward_description
- recipient_criteria
- winning_condition
- reward_type
- source_document_id
- observed_at

Examples:
- Editorial feature.
- Digital advertisement.
- Television advertisement.
- Playlist promotion.
- Broadcast feature.

Do not assume promotional descriptions always provide enough evidence to populate every structured


## 14. Additional Voting Mechanics Model

Voting rules may contain multiple participation methods.

A campaign source may support:
- Free voting
- Paid voting
- Advertisement-based voting
- Mission-based voting
- Other platform-specific methods

### Voting Methods

Fields:
- voting_method_id
- voting_rule_id
- method_type
- enabled
- limit_enabled
- participation_limit
- currency_type
- cost_amount
- cost_unit
- reset_period
- effective_from
- effective_until
- original_source_fields

Do not assume that similarly named fields across platforms have identical meanings.

Preserve original values and field names when semantics are uncertain.

## 15. Additional Timeline Information

Campaign timeline information may include:
- announcement_at
- nomination_start_at
- nomination_end_at
- voting_start_at
- voting_end_at
- result_open_at
- result_announcement_at
- ceremony_at
- broadcast_at

Not every campaign provides every milestone.

Store source timestamps and timezone information. Do not derive missing milestones unless clearly marked as estimates.

## 16. HTML and Rich Content Preservation

Some APIs provide campaign descriptions as HTML.

Preserve:
- Original HTML
- Extracted plain text
- Original language
- Source URL
- Content hash

Extracted text may be used for full-text search and RAG.

Do not discard the original HTML because formatting, images, and embedded information may contain useful context.

## 17. Platform-Specific Field Semantics

Some API fields may be ambiguous, redundant, or apparently contradictory.

For example, a platform may expose:
- A general free-voting flag
- A separate free-voting enabled flag
- A free-voting limit
- A free-voting cost

These must not automatically be treated as interchangeable.

Keep the original fields and document verified interpretations separately.

A mapping should be marked as:
- verified
- provisional
- unknown

Unknown or provisional mappings must not silently become authoritative normalized values.
