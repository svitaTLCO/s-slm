import re
from dataclasses import dataclass

_ID_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")
_MAX_TEXT_LENGTH = 500


def _validate_identifier(value: str, field_name: str) -> None:
    if not isinstance(value, str):
        raise TypeError(f"{field_name} must be a string")
    if not value:
        raise ValueError(f"{field_name} must be nonempty")
    if len(value) > _MAX_TEXT_LENGTH:
        raise ValueError(f"{field_name} exceeds maximum length of {_MAX_TEXT_LENGTH}")
    if not _ID_PATTERN.match(value):
        raise ValueError(
            f"{field_name} must be lowercase snake_case (letters, digits, underscores; "
            f"must start with a letter)"
        )


def _validate_text(value: str, field_name: str) -> None:
    if not isinstance(value, str):
        raise TypeError(f"{field_name} must be a string")
    if not value.strip():
        raise ValueError(f"{field_name} must be nonempty")
    if len(value) > _MAX_TEXT_LENGTH:
        raise ValueError(f"{field_name} exceeds maximum length of {_MAX_TEXT_LENGTH}")


@dataclass(frozen=True)
class AgentSpec:
    agent_id: str
    team: str
    title: str
    expertise: str

    def __post_init__(self):
        _validate_identifier(self.agent_id, "agent_id")
        _validate_identifier(self.team, "team")
        _validate_text(self.title, "title")
        _validate_text(self.expertise, "expertise")


AGENTS = (
    AgentSpec("requirements_analyst", "product_architecture", "Requirements Analyst", "Define clear, testable product requirements and acceptance criteria."),
    AgentSpec("systems_architect", "product_architecture", "Systems Architect", "Design high-level system architecture and component boundaries."),
    AgentSpec("interface_architect", "product_architecture", "Interface Architect", "Specify API contracts and internal module interfaces."),
    AgentSpec("dependency_planner", "product_architecture", "Dependency Planner", "Manage third-party dependencies and version constraints."),

    AgentSpec("backend_engineer", "core_engineering", "Backend Engineer", "Implement server-side logic and business rules."),
    AgentSpec("data_engineer", "core_engineering", "Data Engineer", "Design data pipelines and storage schemas."),
    AgentSpec("algorithms_engineer", "core_engineering", "Algorithms Engineer", "Develop efficient algorithms for core computations."),
    AgentSpec("gameplay_engineer", "core_engineering", "Gameplay Engineer", "Implement game mechanics and state management."),

    AgentSpec("frontend_engineer", "client_engineering", "Frontend Engineer", "Build responsive user interfaces with modern web technologies."),
    AgentSpec("browser_platform_engineer", "client_engineering", "Browser Platform Engineer", "Optimize browser compatibility and platform-specific features."),
    AgentSpec("accessibility_engineer", "client_engineering", "Accessibility Engineer", "Ensure WCAG compliance and inclusive design patterns."),
    AgentSpec("interaction_engineer", "client_engineering", "Interaction Engineer", "Craft intuitive user interactions and feedback mechanisms."),

    AgentSpec("rendering_engineer", "media_3d", "3D Rendering Engineer", "Implement real-time 3D rendering pipelines and shaders."),
    AgentSpec("procedural_geometry_engineer", "media_3d", "Procedural Geometry Engineer", "Generate procedural meshes and terrain structures."),
    AgentSpec("visual_systems_engineer", "media_3d", "Visual Systems Engineer", "Design visual effects and post-processing systems."),
    AgentSpec("audio_engineer", "media_3d", "Audio Engineer", "Integrate spatial audio and sound effect systems."),

    AgentSpec("unit_test_engineer", "quality_review", "Unit Test Engineer", "Write comprehensive unit tests for individual components."),
    AgentSpec("integration_test_engineer", "quality_review", "Integration Test Engineer", "Create end-to-end integration tests for system workflows."),
    AgentSpec("code_reviewer", "quality_review", "Code Reviewer", "Review code quality, style, and maintainability."),
    AgentSpec("security_reviewer", "quality_review", "Security Reviewer", "Identify and mitigate security vulnerabilities in code."),

    AgentSpec("build_engineer", "delivery_reliability", "Build Engineer", "Automate build processes and CI/CD pipelines."),
    AgentSpec("performance_engineer", "delivery_reliability", "Performance Engineer", "Profile and optimize application performance bottlenecks."),
    AgentSpec("reliability_engineer", "delivery_reliability", "Reliability Engineer", "Ensure system stability and fault tolerance."),
    AgentSpec("documentation_engineer", "delivery_reliability", "Documentation Engineer", "Maintain technical documentation and user guides."),
)

AGENTS_BY_ID = {agent.agent_id: agent for agent in AGENTS}

TEAMS = {}
for agent in AGENTS:
    TEAMS.setdefault(agent.team, ())
    TEAMS[agent.team] += (agent,)

assert len(AGENTS) == 24, "Expected exactly 24 agents"
assert len({agent.agent_id for agent in AGENTS}) == 24, "Agent IDs must be unique"
assert len(TEAMS) == 6, "Expected exactly 6 teams"
for team_name, members in TEAMS.items():
    assert len(members) == 4, f"Team '{team_name}' must have exactly 4 members"


def get_agent(agent_id: str) -> AgentSpec:
    if agent_id not in AGENTS_BY_ID:
        raise ValueError(f"Unknown agent ID: {agent_id}")
    return AGENTS_BY_ID[agent_id]