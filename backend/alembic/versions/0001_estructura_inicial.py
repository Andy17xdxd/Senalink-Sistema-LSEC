"""estructura inicial

Crea todas las tablas de SeñaLink (generada con ``alembic revision --autogenerate`` y
completada a mano con dos cosas que Alembic no detecta solo):

1. La fila única de ``estado_modelo``.
2. Un disparador (trigger) que hace ``registro_actividad`` de SOLO INSERCIÓN: la base de
   datos rechaza cualquier UPDATE o DELETE sobre la bitácora (RNF-07).

Revision ID: 0001
Revises:
Create Date: 2026-11-21
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '0001'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Crea la estructura."""
    op.create_table('estado_modelo',
    sa.Column('id', sa.Integer(), autoincrement=False, nullable=False),
    sa.Column('pendiente_entrenamiento', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('version', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('ultima_modificacion_catalogo', sa.DateTime(timezone=True), nullable=True),
    sa.Column('ultimo_entrenamiento', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint('id = 1', name=op.f('ck_estado_modelo_fila_unica')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_estado_modelo'))
    )
    op.create_table('usuario',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nombre_completo', sa.String(length=150), nullable=False),
    sa.Column('usuario', sa.String(length=150), nullable=False),
    sa.Column('password_hash', sa.String(length=255), nullable=False),
    sa.Column('rol', sa.Enum('personal', 'administrador', name='rol_valido', native_enum=False, create_constraint=True, length=20), nullable=False),
    sa.Column('activo', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('intentos_fallidos', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('bloqueado_hasta', sa.DateTime(timezone=True), nullable=True),
    sa.Column('ultimo_acceso', sa.DateTime(timezone=True), nullable=True),
    sa.Column('creado_en', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('actualizado_en', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('intentos_fallidos >= 0', name=op.f('ck_usuario_intentos_no_negativos')),
    sa.CheckConstraint('usuario = lower(usuario)', name=op.f('ck_usuario_usuario_en_minusculas')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_usuario')),
    sa.UniqueConstraint('usuario', name=op.f('uq_usuario_usuario'))
    )
    op.create_table('recurso_visual',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('tipo', sa.Enum('video', 'animacion', 'imagen', name='tipo_recurso_valido', native_enum=False, create_constraint=True, length=20), nullable=False),
    sa.Column('nombre_original', sa.String(length=255), nullable=False),
    sa.Column('ruta', sa.String(length=500), nullable=False),
    sa.Column('mime_type', sa.String(length=100), nullable=False),
    sa.Column('tamano_bytes', sa.Integer(), nullable=False),
    sa.Column('sha256', sa.String(length=64), nullable=False),
    sa.Column('creado_en', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('creado_por_id', sa.Integer(), nullable=True),
    sa.CheckConstraint('tamano_bytes > 0', name=op.f('ck_recurso_visual_tamano_positivo')),
    sa.ForeignKeyConstraint(['creado_por_id'], ['usuario.id'], name=op.f('fk_recurso_visual_creado_por_id_usuario')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_recurso_visual')),
    sa.UniqueConstraint('ruta', name=op.f('uq_recurso_visual_ruta'))
    )
    op.create_table('registro_actividad',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('fecha', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('usuario_id', sa.Integer(), nullable=True),
    sa.Column('usuario_texto', sa.String(length=150), nullable=True),
    sa.Column('nivel', sa.String(length=12), server_default=sa.text("'info'"), nullable=False),
    sa.Column('accion', sa.String(length=50), nullable=False),
    sa.Column('entidad', sa.String(length=50), nullable=True),
    sa.Column('entidad_id', sa.String(length=50), nullable=True),
    sa.Column('detalle', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('ip', sa.String(length=45), nullable=True),
    sa.CheckConstraint("nivel IN ('info','advertencia','error')", name=op.f('ck_registro_actividad_nivel_valido')),
    sa.ForeignKeyConstraint(['usuario_id'], ['usuario.id'], name=op.f('fk_registro_actividad_usuario_id_usuario')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_registro_actividad'))
    )
    op.create_index(op.f('ix_registro_actividad_accion'), 'registro_actividad', ['accion'], unique=False)
    op.create_index('ix_registro_actividad_fecha', 'registro_actividad', ['fecha'], unique=False)
    op.create_index(op.f('ix_registro_actividad_usuario_id'), 'registro_actividad', ['usuario_id'], unique=False)
    op.create_table('sesion',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('usuario_id', sa.Integer(), nullable=False),
    sa.Column('creada_en', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('ultima_actividad', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('cerrada_en', sa.DateTime(timezone=True), nullable=True),
    sa.Column('ip', sa.String(length=45), nullable=True),
    sa.ForeignKeyConstraint(['usuario_id'], ['usuario.id'], name=op.f('fk_sesion_usuario_id_usuario'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_sesion'))
    )
    op.create_index(op.f('ix_sesion_usuario_id'), 'sesion', ['usuario_id'], unique=False)
    op.create_table('expresion',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('codigo', sa.String(length=50), nullable=False),
    sa.Column('texto', sa.String(length=100), nullable=False),
    sa.Column('texto_normalizado', sa.String(length=100), nullable=False),
    sa.Column('categoria', sa.String(length=50), nullable=False),
    sa.Column('recurso_id', sa.Integer(), nullable=False),
    sa.Column('activa', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('creado_en', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('actualizado_en', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('creado_por_id', sa.Integer(), nullable=True),
    sa.CheckConstraint("codigo ~ '^[A-Z0-9_-]{2,50}$'", name=op.f('ck_expresion_codigo_formato')),
    sa.ForeignKeyConstraint(['creado_por_id'], ['usuario.id'], name=op.f('fk_expresion_creado_por_id_usuario')),
    sa.ForeignKeyConstraint(['recurso_id'], ['recurso_visual.id'], name=op.f('fk_expresion_recurso_id_recurso_visual'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_expresion')),
    sa.UniqueConstraint('codigo', name=op.f('uq_expresion_codigo')),
    sa.UniqueConstraint('texto_normalizado', name=op.f('uq_expresion_texto_normalizado'))
    )
    op.create_index(op.f('ix_expresion_activa'), 'expresion', ['activa'], unique=False)
    op.create_index(op.f('ix_expresion_categoria'), 'expresion', ['categoria'], unique=False)
    op.create_table('letra_alfabeto',
    sa.Column('letra', sa.String(length=1), nullable=False),
    sa.Column('recurso_id', sa.Integer(), nullable=False),
    sa.Column('actualizado_en', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("letra ~ '^[A-ZÑ]$'", name=op.f('ck_letra_alfabeto_letra_valida')),
    sa.ForeignKeyConstraint(['recurso_id'], ['recurso_visual.id'], name=op.f('fk_letra_alfabeto_recurso_id_recurso_visual'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('letra', name=op.f('pk_letra_alfabeto'))
    )
    op.create_table('muestra_entrenamiento',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('expresion_id', sa.Integer(), nullable=False),
    sa.Column('secuencia', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('num_fotogramas', sa.Integer(), nullable=False),
    sa.Column('creado_en', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('creado_por_id', sa.Integer(), nullable=True),
    sa.CheckConstraint('num_fotogramas >= 1', name=op.f('ck_muestra_entrenamiento_al_menos_un_fotograma')),
    sa.ForeignKeyConstraint(['creado_por_id'], ['usuario.id'], name=op.f('fk_muestra_entrenamiento_creado_por_id_usuario')),
    sa.ForeignKeyConstraint(['expresion_id'], ['expresion.id'], name=op.f('fk_muestra_entrenamiento_expresion_id_expresion'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_muestra_entrenamiento'))
    )
    op.create_index(op.f('ix_muestra_entrenamiento_expresion_id'), 'muestra_entrenamiento', ['expresion_id'], unique=False)

    # --- Añadido a mano ---------------------------------------------------------------
    op.execute("INSERT INTO estado_modelo (id) VALUES (1)")

    op.execute("""
        CREATE FUNCTION registro_actividad_solo_insercion() RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'registro_actividad es de solo inserción: no se permite % de filas', TG_OP;
        END;
        $$ LANGUAGE plpgsql
    """)
    op.execute("""
        CREATE TRIGGER trg_registro_actividad_solo_insercion
        BEFORE UPDATE OR DELETE ON registro_actividad
        FOR EACH ROW EXECUTE FUNCTION registro_actividad_solo_insercion()
    """)


def downgrade() -> None:
    """Deshace la estructura (¡borra todos los datos!)."""
    op.execute("DROP TRIGGER IF EXISTS trg_registro_actividad_solo_insercion ON registro_actividad")
    op.execute("DROP FUNCTION IF EXISTS registro_actividad_solo_insercion()")
    op.drop_index(op.f('ix_muestra_entrenamiento_expresion_id'), table_name='muestra_entrenamiento')
    op.drop_table('muestra_entrenamiento')
    op.drop_table('letra_alfabeto')
    op.drop_index(op.f('ix_expresion_categoria'), table_name='expresion')
    op.drop_index(op.f('ix_expresion_activa'), table_name='expresion')
    op.drop_table('expresion')
    op.drop_index(op.f('ix_sesion_usuario_id'), table_name='sesion')
    op.drop_table('sesion')
    op.drop_index(op.f('ix_registro_actividad_usuario_id'), table_name='registro_actividad')
    op.drop_index('ix_registro_actividad_fecha', table_name='registro_actividad')
    op.drop_index(op.f('ix_registro_actividad_accion'), table_name='registro_actividad')
    op.drop_table('registro_actividad')
    op.drop_table('recurso_visual')
    op.drop_table('usuario')
    op.drop_table('estado_modelo')
