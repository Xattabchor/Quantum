package javax.microedition.m3g;
public class VertexBuffer extends Object3D {
    public void setPositions(VertexArray positions, float bias) {}
    public void setPositions(VertexArray positions, float bx, float by, float bz) {}
    public void setNormals(VertexArray normals) {}
    public void setColors(VertexArray colors) {}
    public void setTexCoords(int index, Array coords, Transform transform) {}
    public void setTexCoords(int index, VertexArray coords, Transform transform) {}
    public void setPositions(VertexArray positions, float scale, Transform transform) {}
    public void setTexCoords(int index, VertexArray coords, float scale, Transform transform) {}
    public VertexArray getPositions(float[] bias) { return null; }
    public int getVertexCount() { return 0; }
}
