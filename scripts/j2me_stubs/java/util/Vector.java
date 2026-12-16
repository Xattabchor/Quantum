package java.util;
public class Vector<E> implements List<E> {
    public Vector() {}
    public Vector(int initialCapacity) {}
    public Vector(int initialCapacity, int capacityIncrement) {}
    public Vector(Collection<? extends E> c) {}
    public synchronized void copyInto(Object[] anArray) {}
    public synchronized void trimToSize() {}
    public synchronized void ensureCapacity(int minCapacity) {}
    public synchronized void setSize(int newSize) {}
    public int capacity() { return 0; }
    public int size() { return 0; }
    public boolean isEmpty() { return false; }
    public Enumeration<E> elements() { return null; }
    public boolean contains(Object elem) { return false; }
    public int indexOf(Object elem) { return 0; }
    public int indexOf(Object elem, int index) { return 0; }
    public int lastIndexOf(Object elem) { return 0; }
    public int lastIndexOf(Object elem, int index) { return 0; }
    public synchronized E elementAt(int index) { return null; }
    public synchronized E firstElement() { return null; }
    public synchronized E lastElement() { return null; }
    public synchronized void setElementAt(E obj, int index) {}
    public synchronized void removeElementAt(int index) {}
    public synchronized void insertElementAt(E obj, int index) {}
    public synchronized void addElement(E obj) {}
    public synchronized boolean removeElement(Object obj) { return false; }
    public synchronized void removeAllElements() {}
    public synchronized Object clone() { return null; }
    public synchronized Object[] toArray() { return null; }
    public <T> T[] toArray(T[] a) { return null; }
    public E get(int index) { return null; }
    public E set(int index, E element) { return null; }
    public boolean add(E e) { return false; }
    public boolean remove(Object o) { return false; }
    public void add(int index, E element) {}
    public E remove(int index) { return null; }
    public void clear() {}
    public boolean containsAll(Collection<?> c) { return false; }
    public boolean addAll(Collection<? extends E> c) { return false; }
    public boolean addAll(int index, Collection<? extends E> c) { return false; }
    public boolean removeAll(Collection<?> c) { return false; }
    public boolean retainAll(Collection<?> c) { return false; }
    public Iterator<E> iterator() { return null; }
    public List<E> subList(int fromIndex, int toIndex) { return null; }
    public int hashCode() { return 0; }
    public boolean equals(Object o) { return false; }
    public String toString() { return null; }
}
